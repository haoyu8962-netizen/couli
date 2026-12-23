#!/usr/bin/env python3
"""Keep the top of each planning file short, and report how large the planning documents are.

The top of a planning file -- everything above its first section -- says what the file is, how to use it and
what state it is in. Change notes do not go there: a change to a confirmed decision is written up in
docs/changes/, anything else in the commit message, and a reservation or ruling that still holds goes into
the entry it is about (规划/00 §8). Notes used to pile up at the top of every file until readers had tens of
thousands of characters to get through before the first section. On 2026-12-23 the notes that stood as
paragraphs of their own were moved, word for word, into an appendix at the end of each file
("附：历次变更说明"). Some of them still say how the body is to be read, so they stay in the file, but the
appendix takes no new entries. History strung into a file's first paragraph was left where it is.

scripts/doc-limits.json registers four numbers per file: how long the top may be and how many of its
paragraphs may open with a date, and the same two for the appendix. This script fails when a file goes over
any of them.

    python3 scripts/check-doc-size.py             check the working tree
    python3 scripts/check-doc-size.py --staged    check what is staged (the pre-commit hook runs this)
    python3 scripts/check-doc-size.py --report    sizes of files, lines and business rules; never fails
    python3 scripts/check-doc-size.py --tighten   lower the registered limits to today's sizes; never raises one

Exit codes: 0 within the limits; 10 a limit is exceeded, or the registry is missing or unusable; anything else
means the check itself could not run (2 when this script caught the fault, 1 when Python stopped on it). The
hook blocks a commit on 10 only, so a fault in this script cannot stop work on the planning files, while
deleting or breaking the registry does not switch the check off.

--staged holds a commit to account only for the planning files it changes, and for those whose registered
limit it changes. A file that is over its limit already -- a merge can bring that in without running the
hook -- is reported, but does not block a commit that leaves the file alone.
"""

import argparse
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
from typing import Dict, List, NamedTuple, Optional, Set, Tuple
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
PLAN_DIR = "规划"
LIMITS_REL = "scripts/doc-limits.json"
RULES_DIR = "规划/08_业务规则/"

OVER = 10       # not 1: that is what Python itself exits with when it stops on an error
FAULT = 2

# A planning file that is not registered yet: room for a title, one paragraph on what the file is, a pointer.
DEFAULT_LIMIT = {"head_chars": 1500, "head_dated": 1, "notes_chars": 0, "notes_dated": 0}

# Suggested ceilings, used by --report only. Nothing fails on them: most files are far above them today, and
# making unattended sessions cut rule text to get a commit through is a bigger risk than the size itself.
FILE_TARGET = 100_000
LINE_TARGET = 2_000
RULE_TARGET = 3_000

NOTES_TITLE = "附：历次变更说明"
NOTES_HEADING = "## " + NOTES_TITLE       # the appendix the notes were moved into; scripts/sync-oink-docs.py folds it

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE = re.compile(r"^(```|~~~)")
DATED = re.compile(r"^\s*(?:[>*+-]\s+)*(?:\*\*)?20\d\d-\d\d-\d\d")
RULE_ID = re.compile(r"^BR-[A-Z]+-\d+[a-z]?$")
DETAIL_HEADING = re.compile(r"^#### (BR-[A-Z]+-\d+[a-z]?) 细则")

ADVICE = (
    "变更说明不写在规划文件的开头，也不加进末尾的「附：历次变更说明」（规划/00 §8）：\n"
    "  · 改变已确认决定的，写进 docs/changes/ 里对应的变更记录；其余的写在提交说明里。\n"
    "  · 仍然有效的保留、裁定、临时口径，写进它管的那一条正文或细则。\n"
    "不要为了放进一段变更说明去调高上限。scripts/doc-limits.json 里的上限只在三种情况下手工调高，并在 PR 说明里写理由：\n"
    "  · 开头里「这份文件是什么、怎么用、现在什么状态」确实要写长；\n"
    "  · 给文件改了名（把原来那一项的键改成新路径）；\n"
    "  · 修订附录里的错字或链接后变长。"
)
UNREGISTERED = "（这个文件没有在 scripts/doc-limits.json 登记，按默认上限算；改过名的，把原来那一项的键改成新路径）"


class Head(NamedTuple):
    chars: int          # characters above the first section; line breaks are not counted
    dated: List[int]    # 1-based numbers of the lines above the first section that open with a date
    end: int            # how many lines sit above the first section


class Notes(NamedTuple):
    chars: int          # characters in the appendix, its heading and line breaks not counted
    dated: int          # how many of its lines open with a date


class Finding(NamedTuple):
    path: str
    message: str


def nfc(text: str) -> str:
    # macOS can hand back decomposed file names; the registry and Git use composed ones.
    return unicodedata.normalize("NFC", text)


def head_end(lines: List[str]) -> int:
    """Index of the line that opens the first section; len(lines) when the file has no section.

    The title is the first level-1 heading. A level-2 heading that only repeats the end of the title opens no
    section: a rule file starts with '# 08 业务规则 · 7. 提现与打款（BR-WDR）' and then
    '## 7. 提现与打款（BR-WDR）', and what belongs to the top of the file runs on to '### 7.1 规则一览'.
    """
    title: Optional[str] = None
    fenced = False
    for index, line in enumerate(lines):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = HEADING.match(line)
        if not match:
            continue
        level, text = len(match.group(1)), match.group(2)
        if level == 1 and title is None:
            title = text
            continue
        if level == 2 and title is not None and text and title.endswith(text):
            continue
        return index
    return len(lines)


def head_of(text: str) -> Head:
    lines = text.split("\n")
    end = head_end(lines)
    top = lines[:end]
    return Head(sum(len(line) for line in top), [number for number, line in enumerate(top, 1) if DATED.match(line)], end)


def notes_of(text: str) -> Notes:
    """What sits under the appendix heading, up to the next heading of its level or above. A heading that
    only starts with the appendix title ('附：历次变更说明（续）') opens more of the same appendix."""
    chars = dated = level = 0       # level: that of the appendix heading while inside the appendix
    fenced = False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            match = HEADING.match(line)
            if match and match.group(2).startswith(NOTES_TITLE):
                level = len(match.group(1))
                continue
            if match and level and len(match.group(1)) <= level:
                level = 0
        if level:
            chars += len(line)
            dated += bool(not fenced and DATED.match(line))
    return Notes(chars, dated)


def roomy(chars: int) -> int:
    """The limit to register for a text of this size: 50 to 99 characters above it, so that a corrected
    count or typo still fits and a change note does not."""
    return (chars // 50 + 2) * 50


class RegistryError(Exception):
    """scripts/doc-limits.json is missing or cannot be used. Reported like an exceeded limit."""


def parse_limits(text: Optional[str]) -> Tuple[Dict[str, int], Dict[str, Dict[str, int]]]:
    if text is None:
        raise RegistryError("找不到这个文件。它登记各规划文件的上限，和检查脚本一起维护，不能删")
    try:
        data = json.loads(text)
        default = {**DEFAULT_LIMIT, **data.get("default", {})}
        files = {nfc(path): dict(limit) for path, limit in data.get("files", {}).items()}
    except (ValueError, TypeError, AttributeError) as error:
        raise RegistryError(f"不是能用的 JSON（{type(error).__name__}: {error}）") from error
    for name, limit in [("default", default), *files.items()]:
        for key in DEFAULT_LIMIT:
            value = limit.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise RegistryError(f"{name} 的 {key} 不是非负整数")
    return default, files


def limit_for(path: str, default: Dict[str, int], files: Dict[str, Dict[str, int]]) -> Dict[str, int]:
    return {key: {**default, **files.get(path, {})}[key] for key in DEFAULT_LIMIT}


def check(sources: Dict[str, str], default: Dict[str, int], files: Dict[str, Dict[str, int]]) -> List[Finding]:
    found: List[Finding] = []
    for path in sorted(sources):
        head, notes = head_of(sources[path]), notes_of(sources[path])
        limit = limit_for(path, default, files)
        which, hint = ("登记的", "") if path in files else ("默认的", UNREGISTERED)
        if len(head.dated) > limit["head_dated"]:
            where = "、".join(str(number) for number in head.dated)
            found.append(Finding(path, f"开头有 {len(head.dated)} 段以日期开头的说明（第 {where} 行），"
                                       f"{which}上限是 {limit['head_dated']} 段{hint}"))
        if head.chars > limit["head_chars"]:
            found.append(Finding(path, f"开头（前 {head.end} 行）有 {head.chars:,} 字，"
                                       f"{which}上限是 {limit['head_chars']:,} 字{hint}"))
        if notes.dated > limit["notes_dated"]:
            found.append(Finding(path, f"末尾的「附：历次变更说明」有 {notes.dated} 段以日期开头的说明，{which}上限是 "
                                       f"{limit['notes_dated']} 段：附录不再追加{hint}"))
        if notes.chars > limit["notes_chars"]:
            found.append(Finding(path, f"末尾的「附：历次变更说明」有 {notes.chars:,} 字，{which}上限是 "
                                       f"{limit['notes_chars']:,} 字：改错字、修链接可以，不要往旧说明里加内容{hint}"))
    return found


def tightened(sources: Dict[str, str], default: Dict[str, int],
              files: Dict[str, Dict[str, int]]) -> Dict[str, Dict[str, int]]:
    """The registry after lowering every limit to what the file needs today. Limits only ever go down here."""
    result: Dict[str, Dict[str, int]] = {}
    for path in sorted(sources):
        head, notes = head_of(sources[path]), notes_of(sources[path])
        old = limit_for(path, default, files)
        result[path] = {"head_chars": min(old["head_chars"], roomy(head.chars)),
                        "head_dated": min(old["head_dated"], len(head.dated)),
                        "notes_chars": min(old["notes_chars"], roomy(notes.chars) if notes.chars else 0),
                        "notes_dated": min(old["notes_dated"], notes.dated)}
    return result


def raised(sources: Dict[str, str], before: Tuple[Dict[str, int], Dict[str, Dict[str, int]]],
           after: Tuple[Dict[str, int], Dict[str, Dict[str, int]]]) -> Tuple[Set[str], List[str]]:
    """Files whose limit differs between two states of the registry, and a line for each limit that went up."""
    differs: Set[str] = set()
    lines: List[str] = []
    for path in sorted(sources):
        old, new = limit_for(path, *before), limit_for(path, *after)
        if old != new:
            differs.add(path)
        lines += [f"  {path}：{key} {old[key]:,} → {new[key]:,}" for key in DEFAULT_LIMIT if new[key] > old[key]]
    return differs, lines


def limits_text(default: Dict[str, int], files: Dict[str, Dict[str, int]]) -> str:
    data = {
        "说明": "规划/ 各文件的四个上限，由 scripts/check-doc-size.py 检查。"
                "head_chars、head_dated：开头（第一个小节之前）最多多少字、最多几段以日期开头的说明；"
                "notes_chars、notes_dated：末尾「附：历次变更说明」最多多少字、最多几段（附录不再追加）。"
                "python3 scripts/check-doc-size.py --tighten 只会调低。手工调高只用于三种情况，并在 PR 说明里写理由："
                "开头确实要写长、文件改名、修订附录里的错字或链接；不得为了放进变更说明而调高。",
        "default": default,
        "files": {path: files[path] for path in sorted(files)},
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


# ---------------------------------------------------------------- where the text comes from

class Staged(NamedTuple):
    sources: Dict[str, str]         # every planning file as staged
    limits: Optional[str]           # the registry as staged; None when it is not in the index
    limits_before: Optional[str]    # the registry at HEAD; None when there is none
    changed: Set[str]               # the planning files this commit adds or changes


def worktree_sources(root: Path) -> Dict[str, str]:
    # A stray byte must not switch the check off for every file, so undecodable bytes are replaced.
    return {nfc(path.relative_to(root).as_posix()): path.read_text(encoding="utf-8", errors="replace")
            for path in sorted((root / PLAN_DIR).rglob("*.md"))}


def git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True).stdout


def git_text(root: Path, spec: str) -> Optional[str]:
    """A file from the index (':path') or from a commit ('HEAD:path'); None when it is not there."""
    done = subprocess.run(["git", "-C", str(root), "show", spec], capture_output=True)
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def staged_sources(root: Path) -> Optional[Staged]:
    """The planning files and the registry as staged; None when the commit touches neither."""
    touched = {nfc(name.decode("utf-8")) for name in
               git(root, "diff", "--cached", "--name-only", "-z", "--", PLAN_DIR, LIMITS_REL).split(b"\0") if name}
    if not touched:
        return None
    names = [name.decode("utf-8") for name in git(root, "ls-files", "-z", "--", PLAN_DIR).split(b"\0")
             if name.endswith(b".md")]
    sources = {nfc(name): git(root, "show", ":" + name).decode("utf-8", "replace") for name in names}
    return Staged(sources, git_text(root, ":" + LIMITS_REL), git_text(root, "HEAD:" + LIMITS_REL), touched & set(sources))


# ---------------------------------------------------------------- report

def rule_sizes(text: str) -> Dict[str, int]:
    """Characters per business rule in one rule file: its row under 规则一览 plus its 细则 section."""
    sizes: Dict[str, int] = {}
    overview_level = 0      # level of the 规则一览 heading while inside that section
    detail: Optional[str] = None
    for line in text.split("\n"):
        match = HEADING.match(line)
        if match:
            level = len(match.group(1))
            if overview_level and level <= overview_level:
                overview_level = 0
            if "规则一览" in match.group(2):
                overview_level = level
            opened = DETAIL_HEADING.match(line)
            if opened:
                detail = opened.group(1)
            elif level <= 4:
                detail = None
        if detail is not None:
            sizes[detail] = sizes.get(detail, 0) + len(line)
        elif overview_level and line.startswith("|"):
            first = line.strip().strip("|").split("|", 1)[0].strip()
            if RULE_ID.match(first):
                sizes[first] = sizes.get(first, 0) + len(line)
    return sizes


def report(sources: Dict[str, str], default: Dict[str, int], files: Dict[str, Dict[str, int]]) -> str:
    out: List[str] = []
    sizes = sorted(((len(text), path) for path, text in sources.items()), reverse=True)
    out.append(f"规划/ 共 {len(sources)} 个文件，{sum(size for size, _ in sizes):,} 字。")

    heads = sorted(((head_of(text).chars, path) for path, text in sources.items()), reverse=True)
    allowed = sum(limit_for(path, default, files)["head_chars"] for path in sources)
    out.append(f"\n开头（第一个小节之前，超过登记的上限会拦）：合计 {sum(size for size, _ in heads):,} 字，"
               f"登记的上限合计 {allowed:,} 字。最长的：")
    out += [f"  {size:>9,}  {path}" for size, path in heads[:5]]
    appendix = [notes_of(text) for text in sources.values()]
    out.append(f"\n末尾的「附：历次变更说明」（从开头原样移来，不再追加）：合计 {sum(notes.dated for notes in appendix):,} 段、"
               f"{sum(notes.chars for notes in appendix):,} 字。")

    over = [item for item in sizes if item[0] > FILE_TARGET]
    out.append(f"\n单个文件（建议不超过 {FILE_TARGET:,} 字，只报数）：{len(over)} 个超过。最大的：")
    out += [f"  {size:>9,}  {path}" for size, path in sizes[:5]]

    lines = sorted(((len(line), path, number) for path, text in sources.items()
                    for number, line in enumerate(text.split("\n"), 1)), reverse=True)
    long_lines = sum(1 for item in lines if item[0] > LINE_TARGET)
    out.append(f"\n单行（建议不超过 {LINE_TARGET:,} 字，只报数）：{long_lines} 行超过。最长的：")
    out += [f"  {size:>9,}  {path} 第 {number} 行" for size, path, number in lines[:5]]

    rules: Dict[str, int] = {}
    for path in sorted(sources):
        if path.startswith(RULES_DIR):
            for rule, size in rule_sizes(sources[path]).items():
                rules[rule] = rules.get(rule, 0) + size
    if rules:
        ranked = sorted(((size, rule) for rule, size in rules.items()), reverse=True)
        big = sum(1 for size, _ in ranked if size > RULE_TARGET)
        out.append(f"\n单条业务规则（规则一览的一行加细则，建议不超过 {RULE_TARGET:,} 字，只报数）：共 {len(ranked)} 条，"
                   f"中位数 {int(statistics.median(size for size, _ in ranked)):,} 字，{big} 条超过。最大的：")
        out += [f"  {size:>9,}  {rule}" for size, rule in ranked[:5]]
    return "\n".join(out)


# ---------------------------------------------------------------- entry

def run(args: argparse.Namespace) -> int:
    root: Path = args.root
    staged: Optional[Staged] = None
    if args.staged:
        staged = staged_sources(root)
        if staged is None:
            return 0
        sources, limits = staged.sources, staged.limits
    else:
        registry = root / LIMITS_REL
        sources = worktree_sources(root)
        limits = registry.read_text(encoding="utf-8", errors="replace") if registry.is_file() else None
    try:
        default, files = parse_limits(limits)
    except RegistryError as error:
        print(f"{LIMITS_REL}：{error}。", file=sys.stderr)
        if not args.report:
            return OVER
        default, files = dict(DEFAULT_LIMIT), {}       # the report still has sizes to show

    if args.report:
        print(report(sources, default, files))
        return 0
    if args.tighten:
        lowered = tightened(sources, default, files)
        changed = sum(1 for path in lowered if lowered[path] != files.get(path))
        (root / LIMITS_REL).write_text(limits_text(default, lowered), encoding="utf-8")
        print(f"check-doc-size: {LIMITS_REL} 里 {changed} 个文件的上限调低或新登记，其余不变")
        files = lowered

    answerable = set(sources)       # the files this run fails on; a commit answers for what it changes
    if staged is not None:
        answerable = set(staged.changed)
        if staged.limits_before != staged.limits:
            try:
                differs, went_up = raised(sources, parse_limits(staged.limits_before), (default, files))
            except RegistryError:   # no usable registry before this commit: every file answers to the new one
                differs, went_up = set(sources), []
            answerable |= differs
            if went_up:
                print("check-doc-size: 这次提交调高了下面的上限。调高不是用来放变更说明的，请在 PR 说明里写理由：\n"
                      + "\n".join(went_up), file=sys.stderr)

    found = check(sources, default, files)
    blocking = [finding for finding in found if finding.path in answerable]
    standing = [finding for finding in found if finding.path not in answerable]
    if standing:
        print("check-doc-size: 下面这些超限不是这次提交带来的，本次不拦；改到这些文件的提交要处理：", file=sys.stderr)
        for finding in standing:
            print(f"  {finding.path}：{finding.message}", file=sys.stderr)
    for finding in blocking:
        print(f"{finding.path}：{finding.message}", file=sys.stderr)
    if blocking:
        print("\n" + ADVICE, file=sys.stderr)
        return OVER
    if not args.staged:
        print(f"check-doc-size: {len(sources)} 个规划文件的开头与附录都在上限以内")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="规划文件开头与附录的上限检查，以及规划文档的大小报告。")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="检查暂存区而不是工作区（提交钩子用）")
    mode.add_argument("--report", action="store_true", help="只报告文件、行、业务规则的大小，不判失败")
    mode.add_argument("--tighten", action="store_true", help="把登记的上限调低到现在的大小，不会调高")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except Exception as error:      # a fault here must read as "could not check", never as "over the limit"
        detail = error.stderr.decode("utf-8", "replace").strip() if isinstance(error, subprocess.CalledProcessError) else ""
        print(f"check-doc-size: 检查没能运行：{type(error).__name__}: {error}" + (f"\n{detail}" if detail else ""),
              file=sys.stderr)
        return FAULT


if __name__ == "__main__":
    sys.exit(main())
