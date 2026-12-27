#!/usr/bin/env python3
"""Keep dated copies of the written records in couli-runs: hand-offs, notices, briefs, reviews.

couli-runs is not in git, so a record that is emptied or deleted there is gone for good.

  python3 scripts/backup-runs.py              make one copy now
  python3 scripts/backup-runs.py --install    also make one every night at 04:30 (macOS LaunchAgent)
  python3 scripts/backup-runs.py --uninstall  stop the nightly copies; the copies made so far stay

Every copy is a plain folder, ~/couli-runs-backup.noindex/<date>-<time>, that you can open in Finder.
To get a file back, copy or drag it out of there. The newest 14 copies are kept. The ending .noindex
keeps Spotlight from showing every file 14 times.

The files are APFS clones. Finder shows the full size for each copy, but a file takes extra space
only once the record itself is changed or deleted. If a nightly copy fails, macOS shows a
notification.

What is copied: text files in the top three levels (couli-runs, a lane, a task), and one level
deeper the .md files and the review results (review*.json). Left out: everything deeper, git
checkouts, installed packages, build output, images, and files over 1 MB unless they are .md or lie
directly in couli-runs. What could not be read is listed in the log.

The copies are on the same disk. They help after a mistake, not after a broken disk.

Requires macOS and Python >= 3.9, with no third-party dependencies.
"""
import argparse
import ctypes
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

KEEP = 14
LEVELS = 3
MAX_BYTES = 1_000_000
TEXT = {"", ".md", ".txt", ".json", ".jsonl", ".yaml", ".yml", ".tsv", ".csv", ".sh", ".zsh", ".py", ".patch", ".diff"}
SKIP = {"node_modules", "clones", "worktrees", "verify-copies", "trusted", "dist", "build", "Pods", "DerivedData"}
OLD_VERSION = re.compile(r"\.(bak|r\d|rejected)\b.*$")  # brief.md.bak-1217 is still a brief
LABEL = "app.couli.backup-runs"
NAME = re.compile(r"\d{4}-\d\d-\d\d-\d{6}")
clonefile = ctypes.CDLL(None, use_errno=True).clonefile


def default_source():
    common = subprocess.run(
        ["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
    return Path(common.stdout.strip()).parent.parent / "couli-runs" if common.returncode == 0 else None


def records(folder, level=1):
    """Yield every record below folder. Lanes keep working meanwhile, so anything may vanish."""
    try:
        with os.scandir(folder) as entries:
            entries = sorted(entries, key=lambda e: e.name)
    except FileNotFoundError:
        return
    except PermissionError as error:
        print(f"Left out: {error}", file=sys.stderr)
        return
    if level > 1 and any(e.name == ".git" for e in entries):
        return  # a git checkout: git already keeps it
    for entry in entries:
        if entry.is_symlink():
            continue
        if entry.is_dir():
            if level <= LEVELS and entry.name not in SKIP and not entry.name.startswith("."):
                yield from records(entry.path, level + 1)
            continue
        if not entry.is_file():
            continue  # a pipe or a socket
        suffix = os.path.splitext(OLD_VERSION.sub("", entry.name))[1].lower()
        if suffix != ".md":
            review = suffix == ".json" and entry.name.startswith("review")
            if suffix not in TEXT or (level > LEVELS and not review):
                continue
            try:
                if level > 1 and entry.stat().st_size > MAX_BYTES:
                    continue
            except FileNotFoundError:
                continue
        yield Path(entry.path)


def copy_file(record, copy):
    if clonefile(os.fsencode(record), os.fsencode(copy), 0) != 0:
        shutil.copy2(record, copy)  # the target is on another disk


def copies(target):
    return sorted(p for p in target.glob("20*") if p.is_dir() and NAME.fullmatch(p.name))


def backup(source, target):
    if not source.is_dir():
        raise SystemExit(f"Not found: {source}. Nothing was copied.")
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    for left in target.glob("20*.partial"):  # an earlier run was interrupted
        if time.time() - left.stat().st_mtime > 86400:
            shutil.rmtree(left)
    name = time.strftime("%Y-%m-%d-%H%M%S")
    partial = target / f"{name}.partial"
    partial.mkdir(mode=0o700)
    count = 0
    for record in records(source):
        copy = partial / record.relative_to(source)
        copy.parent.mkdir(parents=True, exist_ok=True)
        try:
            copy_file(record, copy)
        except FileNotFoundError:
            continue
        except PermissionError as error:
            print(f"Left out: {error}", file=sys.stderr)
            continue
        count += 1
    before = copies(target)
    earlier = sum(len(files) for _, _, files in os.walk(before[-1])) if before else 0
    if count < earlier / 2:
        # Do not let a wiped folder push the good copies out.
        for old in sorted(target.glob("20*-suspicious"))[:-KEEP]:
            shutil.rmtree(old)
        kept = partial.rename(target / f"{name}-suspicious")
        raise SystemExit(f"Only {count} records left, the copy before has {earlier}. Kept {kept} and removed no copy. "
                         "If this is right, rename the folder without -suspicious.")
    partial.rename(target / name)
    for old in copies(target)[:-KEEP]:
        shutil.rmtree(old)
    print(f"{target / name}: {count} records. Copies kept: {len(copies(target))}")


def agent_file():
    return Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"


def launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def install(source, target):
    script = target / "backup-runs.py"  # worktrees come and go, so the nightly run uses its own copy
    if Path(__file__).resolve() != script:
        shutil.copy2(__file__, script)
    log = str(target / "backup.log")
    agent_file().parent.mkdir(parents=True, exist_ok=True)
    agent_file().write_bytes(plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": ["/usr/bin/python3", str(script), "--source", str(source), "--target", str(target), "--notify"],
        "StartCalendarInterval": {"Hour": 4, "Minute": 30},
        "StandardOutPath": log, "StandardErrorPath": log, "LowPriorityIO": True, "Nice": 10,
    }))
    domain = f"gui/{os.getuid()}"
    launchctl("bootout", f"{domain}/{LABEL}")
    loaded = launchctl("bootstrap", domain, str(agent_file()))
    if loaded.returncode != 0:
        raise SystemExit(f"macOS did not accept the nightly job: {loaded.stderr.strip()}")
    print(f"A copy is made every night at 04:30. Log: {log}")


def uninstall():
    launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    agent_file().unlink(missing_ok=True)
    print("The nightly copies are off. The copies made so far are still there.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, help="the run-records folder (default: couli-runs next to this repository)")
    parser.add_argument("--target", type=Path, default=Path.home() / "couli-runs-backup.noindex")
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--notify", action="store_true", help="show a macOS notification if the copy fails")
    args = parser.parse_args()
    if args.uninstall:
        return uninstall()
    source, target = args.source or default_source(), args.target.resolve()
    if source is None:
        raise SystemExit("Pass --source: this script is not inside the couli repository.")
    try:
        backup(source.resolve(), target)
    except BaseException:
        if args.notify:
            # lint: no-result the backup has already failed and is re-raised below; the notice is a courtesy
            subprocess.run(["osascript", "-e", f'display notification "看 {target}/backup.log" with title "couli-runs 备份失败"'])
        raise
    if args.install:
        install(source.resolve(), target)


if __name__ == "__main__":
    sys.exit(main())
