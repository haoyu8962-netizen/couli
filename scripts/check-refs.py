#!/usr/bin/env python3
"""Check that the planning and design documents agree with themselves.

Every rule here is one that was broken before and found by a reader, not by a check:

  section    「规划/04 §7」 names a section that is not there
  id         a BR / CAP / AC / F / D / Q / C number is cited but defined nowhere
  duplicate  one number is defined by two rows
  count      「（34 条）」 or 「已确认 13、默认假设 15」 is not what the table below holds
  pending    规划/08 §14.1, §14.2 or §15.1 does not list exactly the rules that have that status in the index
  anchor     a link to a heading, in this file or another, that no heading there answers
  status     the index of 规划/08 and the topic file disagree on the status of a rule
  code       an error code is cited but not allocated in 规划/08 §13.11, or 规划/04 §7 lists other codes
  board      one board file is given two different sha256 values
  file       a path in backticks or a relative link leads to no file
  register   a change record or ADR is missing from the register in 规划/00 §7 (ADRs: from docs/adr/README.md)
  table      a table row has more cells than its header, so the page drops the rest
  markup     <placeholder> or a pair of lone ~ outside backticks, which the page swallows; a Mermaid label with
             brackets inside and no quotes, which breaks the whole drawing
  redline    a personal path or a network address (the repository is public)

Records of the past (docs/changes, docs/research, docs/proposals, archives, the notes appendix of a planning file)
may name things that have since moved, so only table, markup and redline apply to them.

Markdown is read by scripts/check-devlog.py, which was compared with what Hugo builds. Standard library only,
Python 3.9 or later. Exit code: 0 clean, 1 findings, 2 the check itself could not run.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import posixpath
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Set, Tuple
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
RULES = "规划/08_业务规则/"
HISTORY = re.compile(r"^docs/(?:changes|research|proposals)/|(?:^|/)_archive/|^design/brand/(?:reviews|evidence)/|^design/brand/delivery-")
SITE = "site/content/"                              # scripts/check-devlog.py checks these pages
APPENDIX = re.compile(r"^## 附：历次变更说明")

# Numbers that are cited on purpose although nothing defines them. Each needs its reason; an entry that is no
# longer cited, or is defined by now, is reported, so this list cannot collect leftovers.
RESERVED_IDS = {
    "BR-TEXT-27": "为设计标准整改 DSX-05「品牌语气」预留（08 README）",
}
# Paths the documents name although this repository does not hold them, by reason.
ABSENT_PATHS = {
    "site/content/devlog/apk-practice.md": "只留本机，不进公开仓库（.gitignore）",
    "design/principles.md": "设计标准整改里待写的一份",
}


class Finding(NamedTuple):
    rule: str
    path: str
    line: int
    message: str


def load_devlog():
    spec = importlib.util.spec_from_file_location("couli_check_devlog", ROOT / "scripts" / "check-devlog.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module                 # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


devlog = load_devlog()


class Doc:
    """One file: `lines` holds (number, text) outside code blocks, `live` the part that has to be right today."""

    def __init__(self, path: str, text: str):
        self.path = path
        self.page = devlog.parse_page(path, text)
        self.lines: List[Tuple[int, str]] = list(self.page.body())
        end = next((number for number, line in self.lines if APPENDIX.match(line)), None)
        past = bool(HISTORY.search(path)) or path.startswith(SITE)
        self.live = [] if past else [(n, line) for n, line in self.lines if end is None or n < end]


def cells(row: str) -> List[str]:
    """The cells of a table row; a pipe in a code span or behind a backslash separates nothing."""
    masked = re.sub(r"\\\||`[^`]*`", lambda m: "\0" * len(m.group(0)), row)
    start, found = 0, []
    for match in re.finditer(r"\|", masked):
        found.append(row[start: match.start()].strip())
        start = match.end()
    found.append(row[start:].strip())
    if found and not found[0]:
        found = found[1:]
    if found and not found[-1]:
        found = found[:-1]
    return found


DELIMITER = re.compile(r"^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$")


def tables(lines: List[Tuple[int, str]]) -> Iterable[Tuple[int, List[str], List[Tuple[int, List[str]]]]]:
    """(line of the header, header cells, [(line, cells) of each row])."""
    at = 0
    while at + 1 < len(lines):
        if "|" in lines[at][1] and "|" in lines[at + 1][1] and DELIMITER.match(lines[at + 1][1]):
            end = at + 2
            while end < len(lines) and lines[end][1].strip() and "|" in lines[end][1]:
                end += 1
            yield lines[at][0], cells(lines[at][1]), [(n, cells(line)) for n, line in lines[at + 2: end]]
            at = end
        else:
            at += 1


HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)(?=[.、\s　]|$)")
SECTION_REF = re.compile(r"(?<![\d.\-A-Za-z/])(?:规划/)?(0\d|1[0-2]) ?§ ?(\d+(?:\.\d+)*)")


def bare(cell: str) -> str:
    return re.sub(r"[*~`]", "", cell).strip()


def check_sections(docs: Dict[str, Doc]) -> Iterable[Finding]:
    known: Dict[str, Set[str]] = defaultdict(set)
    for path, doc in docs.items():
        file = re.match(r"规划/(\d\d)_", path)
        if not file:
            continue
        for _, line in doc.lines:
            heading = HEADING.match(line)
            number = NUMBERED.match(heading.group(2)) if heading else None
            if number:
                known[file.group(1)].add(number.group(1))
        for _, _, rows in tables(doc.lines):        # 04 §4.1 is a row of the table in 04 §4
            known[file.group(1)].update(bare(row[0]) for _, row in rows if row and re.fullmatch(r"\d+\.\d+", bare(row[0])))
    for path, doc in docs.items():
        for number, line in doc.live:
            for ref in SECTION_REF.finditer(line):
                if known[ref.group(1)] and ref.group(2) not in known[ref.group(1)]:
                    yield Finding("section", path, number, f"「{ref.group(0)}」指向的小节不存在")


# Where each kind of number is defined, and what a defining first cell looks like.
KINDS = {
    "BR": (RULES, re.compile(r"BR-[A-Z]+-\d+")),
    "CAP": ("规划/09_", re.compile(r"CAP-[A-Z0-9]+-\d+[a-z]?")),
    "F": ("规划/01_", re.compile(r"F-[A-Z0-9]+-\d+")),
    "AC": ("规划/10_", re.compile(r"AC-[A-Z0-9]+-\d+(?:-[A-Z]+)?")),
    "D": ("规划/00_", re.compile(r"D\d{1,2}")),
    "Q": ("规划/06_", re.compile(r"Q-[A-Z]\d+")),
    "C": (RULES + "14_", re.compile(r"C-\d+")),
}
CITED = re.compile(r"(?<![A-Za-z0-9\-_/])(BR-[A-Z]+-\d+|CAP-[A-Z0-9]+-\d+|F-[A-Z][A-Z0-9]*-\d+|AC-[A-Z][A-Z0-9]*-\d+|Q-[A-F]\d+)(?![\d])")


def definitions(docs: Dict[str, Doc]) -> Dict[str, List[Tuple[str, int]]]:
    found: Dict[str, List[Tuple[str, int]]] = defaultdict(list)
    for home, pattern in KINDS.values():
        for path, doc in docs.items():
            if not path.startswith(home) or path.endswith("README.md"):
                continue
            for _, _, rows in tables(doc.live):
                for number, row in rows:
                    first = pattern.match(bare(row[0])) if row else None
                    if first and re.match(r"$|[（(\s]", bare(row[0])[first.end():]):
                        found[first.group(0)].append((path, number))
            for number, line in doc.live:           # 规划/06 defines Q-B1 … Q-B5 by a heading
                first = pattern.match(re.sub(r"^#{2,6}\s+", "", line)) if line.startswith("##") else None
                if first and first.group(0) not in found:
                    found[first.group(0)].append((path, number))
    return found


def check_ids(docs: Dict[str, Doc]) -> Iterable[Finding]:
    defined = definitions(docs)
    known = set(defined)
    known |= {re.sub(r"(?<=\d)(?:[a-z]|-[A-Z]+)$", "", name) for name in defined}      # AC-S1-34 for AC-S1-34-TB
    known |= {"AC-" + name[2:] for name in defined if name.startswith("F-")}            # 01: AC-xx has the number of F-xx
    # AC-MONEY-001 or F-AND-78 are numbers of other documents: only a family that is defined here is held to it.
    def family(name: str) -> str:
        return re.sub(r"\d+$", "", name) if name.startswith("Q-") else name.rsplit("-", 1)[0]

    families = {family(name) for name in known}
    seen: Set[str] = set()
    for path, doc in docs.items():
        for number, line in doc.live:
            for match in CITED.finditer(line):
                name = match.group(1)
                seen.add(name)
                if re.match(r"AC-[A-Z]+-0\d\d$", name):
                    continue                        # AC-TRADE-001 is a number of the old back-end plan (08 §13.2)
                if name not in known and name not in RESERVED_IDS and (family(name) in families or name.startswith(("BR-", "CAP-"))):
                    yield Finding("id", path, number, f"{name} 没有定义行")
    if any(path.startswith(RULES) for path in docs):
        for name, reason in RESERVED_IDS.items():
            if name in known or name not in seen:
                yield Finding("id", "scripts/check-refs.py", 1, f"RESERVED_IDS 里的 {name}（{reason}）已经定义或不再被引用，删掉这一项")


def check_duplicates(docs: Dict[str, Doc]) -> Iterable[Finding]:
    """A BR number has one row in 「规则一览」, a task one row in 规划/05 §3."""
    for path, doc in docs.items():
        if path.startswith(RULES) and re.match(r"(?:0[2-9]|1[0126])_", path[len(RULES):]):
            pattern, table = KINDS["BR"][1], "规则一览"
        elif path.startswith("规划/05_"):
            pattern, table = re.compile(r"(?:CT|B[123]|F1|APP|HM|QA|DSX)-\d+[a-z]?"), "3."
        else:
            continue
        seen: Dict[str, int] = {}
        heading = ""
        titles = {n: m.group(2) for n, line in doc.live for m in [HEADING.match(line)] if m}
        starts = sorted(titles)
        for header, _, rows in tables(doc.live):
            heading = next((titles[n] for n in reversed(starts) if n < header), "")
            if not (table in heading if table != "3." else heading.startswith("3.")):
                continue
            for number, row in rows:
                name = pattern.fullmatch(bare(row[0])) if row else None
                if name and name.group(0) in seen:
                    yield Finding("duplicate", path, number, f"{name.group(0)} 在第 {seen[name.group(0)]} 行已经定义过")
                elif name:
                    seen[name.group(0)] = number


STATES = ("已确认", "默认假设", "待决策", "待验证", "废弃")
COUNTED = re.compile(r"（(?:共 ?)?(\d+) ?[项条张]）\s*$")
SUMMARY = re.compile(r"共 (\d+) 条（((?:(?:" + "|".join(STATES) + r") \d+[、；）（]?)+)")


def state_of(cell: str) -> str:
    text = bare(cell)
    return next((state for state in STATES if text.startswith(state)), "")


def topic_states(doc: Doc) -> Dict[str, str]:
    """{BR number: status} from 「规则一览」 of a topic file."""
    found = {}
    for _, header, rows in tables(doc.live):
        names = [bare(cell) for cell in header]
        if "状态" not in names or not names[0].startswith("编号"):
            continue
        column = names.index("状态")
        for _, row in rows:
            name = KINDS["BR"][1].fullmatch(bare(row[0])) if row else None
            if name and len(row) > column:
                found.setdefault(name.group(0), state_of(row[column]))
    return found


def check_counts(docs: Dict[str, Doc]) -> Iterable[Finding]:
    for path, doc in docs.items():
        live = doc.live
        for at, (number, line) in enumerate(live):
            heading = HEADING.match(line)
            stated = COUNTED.search(line) if heading else None
            if not stated:
                continue
            below = []
            for item in live[at + 1:]:
                other = HEADING.match(item[1])
                if other and len(other.group(1)) <= len(heading.group(1)):
                    break
                below.append(item)
            rows = [sum(1 for _, row in body if row and bare(row[0])) for _, _, body in tables(below)]
            if rows and int(stated.group(1)) not in (sum(rows), rows[0]):
                yield Finding("count", path, number, f"标题写 {stated.group(1)}，下面的表有 {sum(rows)} 行")
    index = docs.get(RULES + "README.md")
    listed = topic_states(index) if index else {}
    for path, doc in docs.items():
        if not path.startswith(RULES) or path.endswith("README.md"):
            continue
        states = topic_states(doc)
        prefix = Counter(name.rsplit("-", 1)[0] for name in states).most_common(1)
        if not prefix or not re.match(r"(?:0[2-9]|1[0126])_", path[len(RULES):]):
            continue
        for name, state in states.items():
            if index and listed.get(name) != state:
                yield Finding("status", index.path, 1, f"{name} 在索引里是「{listed.get(name) or '没有'}」，在 {path} 里是「{state}」")
        for number, line in doc.live[:20]:
            summary = SUMMARY.search(line)
            if not summary:
                continue
            real = Counter(states.values())
            said = {state: int(n) for state, n in re.findall("(" + "|".join(STATES) + r") (\d+)", summary.group(2))}
            if int(summary.group(1)) != len(states) or any(real[state] != n for state, n in said.items()):
                counted = "、".join(f"{state} {real[state]}" for state in STATES if real[state])
                yield Finding("count", path, number, f"开头写「{summary.group(0)}」，规则一览里是共 {len(states)} 条（{counted}）")


def part_of(doc: Doc, title: str) -> List[Tuple[int, str]]:
    """The lines under the heading that starts with `title`, up to the next heading of its level."""
    inside, level, part = False, 0, []
    for number, line in doc.live:
        heading = HEADING.match(line)
        if heading and inside and len(heading.group(1)) <= level:
            break
        if heading and heading.group(2).startswith(title):
            inside, level = True, len(heading.group(1))
        elif inside:
            part.append((number, line))
    return part


LISTED = (("14_", "14.1", "待决策"), ("14_", "14.2", "默认假设"), ("15_", "15.1", "待验证"))


def check_pending(docs: Dict[str, Doc]) -> Iterable[Finding]:
    """The summaries of what is still open are copies of the index; a rule added to one was forgotten in the other."""
    index = docs.get(RULES + "README.md")
    if index is None:
        return
    listed = topic_states(index)
    for number, line in index.live:
        if line.startswith("状态计数"):
            said = {state: int(n) for state, n in re.findall("(" + "|".join(STATES) + r") (\d+)", line.split("。", 1)[0])}
            real = Counter(listed.values())
            if said != dict(real):
                yield Finding("count", index.path, number, f"状态计数写 {said}，索引里数出来是 {dict(real)}")
            break
    else:
        yield Finding("count", index.path, 1, "找不到「状态计数」一行，写法变了就同步改 check-refs.py")
    for start, title, state in LISTED:
        doc = next((doc for path, doc in docs.items() if path.startswith(RULES + start)), None)
        if doc is None:
            continue
        here = {name for name in section_names(doc, title)}
        want = {name for name, now in listed.items() if now == state}
        for name in sorted(here ^ want):
            yield Finding("pending", doc.path, 1, f"§{title} " + (f"漏了「{state}」的 {name}" if name in want else f"多了 {name}，它在索引里不是「{state}」"))


def section_names(doc: Doc, title: str) -> Iterable[str]:
    part = part_of(doc, title)
    return (bare(row[0]) for _, _, rows in tables(part) for _, row in rows if row and KINDS["BR"][1].fullmatch(bare(row[0])))


def slug(heading: str) -> str:
    """The id GitHub gives a heading, which the documents link to."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    return re.sub(r"[^\w\- ]", "", re.sub(r"[`*]", "", text).strip().lower()).replace(" ", "-")


def check_anchors(docs: Dict[str, Doc]) -> Iterable[Finding]:
    ids: Dict[str, Set[str]] = {}
    for path, doc in docs.items():
        for number, line in doc.live:
            for target, fragment in re.findall(r"\]\(<?([^)\s#>]*\.md)?#([^)\s>]+)>?\)", line):
                aim = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(target))) if target else path
                if aim not in docs:
                    continue                        # check_files speaks about files that are not there
                if aim not in ids:
                    heads = Counter(slug(m.group(2).rstrip("# ")) for _, text in docs[aim].page.body() for m in [HEADING.match(text)] if m)
                    ids[aim] = {name if not n else f"{name}-{n}" for name, times in heads.items() for n in range(times)}
                    ids[aim] |= {found for text in docs[aim].page.lines for found in re.findall(r"""\b(?:id|name)=["']([^"']+)""", text)}
                if unquote(fragment).lower() not in {name.lower() for name in ids[aim]}:
                    yield Finding("anchor", path, number, f"{aim} 里没有标题对得上 #{unquote(fragment)}")


def section_codes(doc: Optional[Doc], title: str) -> Set[str]:
    """Codes in the first column of the tables under the heading that starts with `title`."""
    if doc is None:
        return set()
    part = part_of(doc, title)
    return {code for _, _, rows in tables(part) for _, row in rows if row for code in re.findall(r"^[1-5]\d{4}\b", bare(row[0]))}


def check_codes(docs: Dict[str, Doc]) -> Iterable[Finding]:
    def file(start: str) -> Optional[Doc]:
        return next((doc for path, doc in docs.items() if path.startswith(start)), None)

    allocated = section_codes(file(RULES + "13_"), "13.11")
    model = file("规划/04_")
    if file(RULES + "13_") is None or model is None:
        return
    repeated = section_codes(model, "7.")
    if not allocated or not repeated:
        yield Finding("code", model.path, 1, "08 §13.11 或 04 §7 的错误码表读不到了，表头或章节号变了就同步改 check-refs.py")
        return
    for code in sorted(allocated ^ repeated):
        where = "08 §13.11 有、04 §7 没有" if code in allocated else "04 §7 有、08 §13.11 没有"
        yield Finding("code", model.path, 1, f"错误码 {code}：{where}")
    for path, doc in docs.items():
        for number, line in doc.live:
            for code in re.findall(r"`([1-5]0[1-9]\d{2}|[1-5]00[0-4]\d)`|error\.([1-5]\d{4})\b", line):
                name = code[0] or code[1]
                if name not in allocated and name not in repeated:
                    yield Finding("code", path, number, f"错误码 {name} 没有在 08 §13.11 分配")


BOARD = re.compile(r"([\w\-.]+\.dc\.html)`?\s*(?:（`?|\|\s*`?)([0-9a-f]{8,64})(?![0-9a-f])")


def check_boards(docs: Dict[str, Doc]) -> Iterable[Finding]:
    first: Dict[str, Tuple[str, str, int]] = {}
    for path, doc in docs.items():
        for number, line in doc.live:
            for name, digest in BOARD.findall(line):
                sha, where, at = first.setdefault(name, (digest, path, number))
                if not (sha.startswith(digest) or digest.startswith(sha)):
                    yield Finding("board", path, number, f"{name} 的 sha256 写 {digest[:12]}，{where}:{at} 写 {sha[:12]}")


OWN_PATH = re.compile(r"`((?:docs|design|规划|scripts|site|\.githooks)/[^`*<>{}…]*?\.(?:md|py|json|css|js|svg|png|sh|html|toml|yaml))(?:[#:][^`]*)?`")
LINK = re.compile(r"\]\(<?([^)\s#>]+?\.\w{1,5})>?(?:#[^)]*)?(?:\s+\"[^\"]*\")?\)")


def check_files(docs: Dict[str, Doc], tracked: Set[str]) -> Iterable[Finding]:
    folders = {"/".join(name.split("/")[:depth]) for name in tracked for depth in range(1, name.count("/") + 1)}
    for path, doc in docs.items():
        for number, line in doc.live:
            for name in OWN_PATH.findall(line):
                if name not in tracked and name not in ABSENT_PATHS and not re.search(r"\s|NNNN|xxxx", name):
                    yield Finding("file", path, number, f"`{name}` 不在仓库里")
            for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
                if re.match(r"[a-z]+:|//|/", target):
                    continue
                parts: List[str] = path.split("/")[:-1]
                for step in unquote(target).split("/"):
                    if step == "..":
                        parts = parts[:-1]
                    elif step not in ("", "."):
                        parts.append(step)
                if "/".join(parts) not in tracked and "/".join(parts) not in folders:
                    yield Finding("file", path, number, f"链接 {target} 打不开")


def check_register(docs: Dict[str, Doc], tracked: Set[str]) -> Iterable[Finding]:
    overview = next((path for path in docs if path.startswith("规划/00_")), None)
    if overview is None:
        return
    for folder, book in (("docs/changes/", overview), ("docs/adr/", "docs/adr/README.md")):
        text = docs[book].page.text if book in docs else ""
        for name in sorted(tracked):
            if name.startswith(folder) and name.endswith(".md") and not name.endswith("README.md"):
                if name[len(folder):] not in text and name[len(folder):-3] not in text:
                    yield Finding("register", book, 1, f"没有登记 {name}")


# One ~ opens a strike-through where text follows it, and a later one closes it where text stands before it:
# "用 ~/a 或 ~/b" is safe, "18~24 或 30~40" is not.
STRUCK = re.compile(r"(?<![~\\])~(?![~\s]).*?[^~\s\\]~(?!~)")
VERSIONED = re.compile(r"SDK|版本|微信|Android|iOS|安卓|鸿蒙|百川|framework")


BARE_LABEL = re.compile(r"(?<=\w)\[(?![\"(\[/\\])([^\]]*)\]")


def check_rendering(docs: Dict[str, Doc]) -> Iterable[Finding]:
    for path, doc in docs.items():
        if path.startswith(SITE):
            continue
        for number, written, columns in devlog.dropped_cells(doc.lines):
            yield Finding("table", path, number, f"这一行有 {written} 格，表头只有 {columns} 列，多出的格不显示")
        for number, message in devlog.swallowed_tags(doc.lines):
            yield Finding("markup", path, number, message)
        for number, line in doc.lines:
            plain = re.sub(r"~~.*?~~", "", devlog.inline_text(line))
            if STRUCK.search(plain):
                yield Finding("markup", path, number, "一行里有两个单独的 ~，网站会把中间的字显示成删除线；写成「约」「到」或放进反引号")
        drawing = ""
        for number, line in enumerate(doc.page.lines, 1):
            fence = re.match(r"\s*(?:```|~~~)\s*(\w*)", line)
            if fence:
                drawing = "" if drawing else fence.group(1) or "text"
            elif drawing == "mermaid" and any(re.search(r"[(){}]", label) for label in BARE_LABEL.findall(line)):
                yield Finding("markup", path, number, "Mermaid 方框里的字带括号却没有加双引号，整张图画不出来")


def check_redlines(docs: Dict[str, Doc]) -> Iterable[Finding]:
    for path, doc in docs.items():
        if not path.startswith(SITE):
            for item in devlog.check_redline(doc.page):
                line = doc.page.lines[item.line - 1]
                addresses = re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", line)
                if "网络地址" in item.message and VERSIONED.search(line) and addresses and all(re.match(r"[2-8]\.[0-3]\.", a) for a in addresses):
                    continue                        # 微信 8.0.45.51, 百川 5.0.2.6: four-part version numbers
                yield Finding("redline", path, item.line, item.message)


def check(files: Dict[str, str], tracked: Set[str]) -> List[Finding]:
    """All findings for `files` ({path: text}); `tracked` is every path the repository holds."""
    docs = {path: Doc(path, text) for path, text in sorted(files.items())}
    found: List[Finding] = []
    for rule in (check_sections, check_ids, check_duplicates, check_counts, check_codes, check_boards, check_pending,
                 check_anchors, check_rendering, check_redlines):
        found += rule(docs)
    for rule in (check_files, check_register):
        found += rule(docs, tracked)
    return sorted(set(found), key=lambda item: (item.path, item.line, item.rule, item.message))


def tracked_paths(root: Path) -> Set[str]:
    """What Git tracks or would add: a new page counts before it is committed, an ignored one never does."""
    listed = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "--cached", "--others", "--exclude-standard"],
                            cwd=root, check=True, capture_output=True, text=True, encoding="utf-8",
                            env={key: value for key, value in os.environ.items() if not key.startswith("GIT_")}).stdout.splitlines()
    return {name for name in listed if (root / name).is_file()}


def read(root: Path, tracked: Set[str]) -> Dict[str, str]:
    wanted = [name for name in tracked if name.endswith(".md") and (
        "/" not in name and name in ("CLAUDE.md", "README.md", "REVIEW.md") or name.startswith(("规划/", "design/", "docs/")))]
    return {name: (root / name).read_text(encoding="utf-8") for name in wanted}


def main() -> int:
    parser = argparse.ArgumentParser(description="检查规划与设计文档里的编号、引用、计数和表格")
    parser.add_argument("--rule", action="append", help="只看这一类，可重复")
    args = parser.parse_args()
    try:
        tracked = tracked_paths(ROOT)
        found = check(read(ROOT, tracked), tracked)
    except (OSError, UnicodeError, subprocess.CalledProcessError) as error:
        print(f"[refs] 没有检查成：{error}", file=sys.stderr)
        return 2
    found = [item for item in found if not args.rule or item.rule in args.rule]
    for item in found:
        print(f"[refs] {item.path}:{item.line} [{item.rule}] {item.message}")
    print(f"[refs] {'有 ' + str(len(found)) + ' 处要改' if found else 'OK'}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
