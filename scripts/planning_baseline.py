"""Read the planning files as they are now and as they were where this branch left main.

Shared by scripts/test-id-stability.py and scripts/acceptance/. The baseline is the merge base of HEAD and
origin/main, so a branch is compared with the main it started from, not with whatever main has become."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = "规划"
# The row that defines an id: the id alone in the first cell of a table row.
DEFINED = re.compile(r"^\|\s*[~*]*((?:BR-[A-Z]+|CAP-[A-Z0-9]+)-\d+[a-z]?|D\d+)[~*]*\s*\|")


def git(*args: str) -> str:
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout


def base() -> str | None:
    """The commit this branch left main at, or None when origin/main is not there to compare with."""
    try:
        return git("merge-base", "HEAD", "origin/main").strip()
    except subprocess.CalledProcessError:
        return None


def base_files(commit: str) -> dict[str, str]:
    names = [name for name in git("ls-tree", "-r", "--name-only", commit, "--", PLAN).splitlines() if name.endswith(".md")]
    return {name: git("show", f"{commit}:{name}") for name in names}


def now_files() -> dict[str, str]:
    return {path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8") for path in sorted((ROOT / PLAN).rglob("*.md"))}


HOME = {"BR": "规划/08_业务规则/", "CAP": "规划/09_平台能力验证/", "D": "规划/00_"}   # where each kind of id is defined


def defined_ids(files: dict[str, str]) -> set[str]:
    """Ids that open a table row in the part of 规划/ that defines their kind. A row elsewhere only cites."""
    found = set()
    for name, text in files.items():
        for line in text.split("\n"):
            match = DEFINED.match(line)
            if match and name.startswith(HOME[re.match(r"[A-Z]+", match.group(1)).group(0)]):
                found.add(match.group(1))
    return found


def changed_paths(commit: str) -> list[str]:
    """Everything that differs from the baseline: committed, staged, unstaged and untracked."""
    tracked = git("diff", "--name-only", commit).splitlines()
    return sorted(set(tracked) | set(git("ls-files", "--others", "--exclude-standard").splitlines()))
