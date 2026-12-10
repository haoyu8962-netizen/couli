#!/usr/bin/env python3
"""Lint the hand-written pages of the docs site so stale or malformed records are caught by a script.

Covers site/content/devlog/, site/content/context/ and site/content/AGENTS.md (the mirrored
sections plan/, decisions/, design/ are generated and checked by sync-oink-docs.py --check).

Checks (ERROR fails the run, WARN does not):
  front-matter  title and description present; a dated file name carries the same date
  status        dated pages declare doc_status: 现行 | 快照 | 已被取代; 已被取代 names its successor
  required      architecture/, audits/, reports/ pages carry the mandatory blocks (devlog/workflow.md §四)
  pending-pr    a pull request written as pending that is already merged on remote main
  commit        a baseline commit that is on neither repository's remote main
  draft-age     draft: true for more than DRAFT_DAYS days
  idle          a dated page still marked 现行 that nobody touched for IDLE_DAYS days
  link          a site link to a page or anchor that does not exist
  fields        {.fields} under a table of four or more columns (it is rendered as a field list)
  redline       personal absolute paths or network addresses in a public repository

A 快照 page is a record frozen at its date: its body is not rewritten. What changed afterwards goes
into a "后续进展" callout at the top; with that callout in place, pending-pr findings in the frozen
body are not reported.

Usage (from the repository root):
  python3 scripts/check-devlog.py            # report; exit 1 when there is an ERROR
  python3 scripts/check-devlog.py --json     # findings as JSON
Requires Python >= 3.9, no third-party dependencies.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
CONTENT = REPO_ROOT / "site" / "content"
STATIC = REPO_ROOT / "site" / "static"
GENERATED_PAGES = {"devlog/lanes.md"}                      # written by sync-dev-lanes.py
HANDWRITTEN = ("devlog", "context", "AGENTS.md", "_index.md")
MIRRORED = ("plan", "decisions", "design")
REQUIRED_DIRS = ("devlog/architecture/", "devlog/audits/", "devlog/reports/")
REQUIRED_EXEMPT = {"report-template.md"}
STATUSES = ("现行", "快照", "已被取代")
DRAFT_DAYS = 7
IDLE_DAYS = 14

# Both repositories moved to a new GitHub account on 2026-11-13 and their pull-request numbers started
# again from 1. History before these commits belongs to the old numbering: "#48" there is another
# pull request, so only commits after the boundary say which of today's numbers are merged.
MIGRATION_BASE = {"plan": "62b5c99", "code": "0bea8205d"}

DATED = re.compile(r"(\d{4})(\d{2})(\d{2})-")
ANCHOR = re.compile(r"\{#([A-Za-z0-9_-]+)\}")
SITE_LINK = re.compile(r"\]\((/[^)\s]*)\)")
# "#48" as a pull request: after "PR", or after anything but a Latin word character or a URL / anchor /
# entity character. A Chinese character in front ("规划#48", "等#1150") is fine.
PR_REF = re.compile(r"(?:(?<=PR)|(?<![A-Za-z0-9_\]{&/#]))#(\d{1,5})(?!\d)")
SEGMENT = re.compile(r"[|。；;]")
PENDING = re.compile(r"待合并|未合并|尚未合并|还没合并|没有合并|没合并|等[^，。；|]{0,8}合并|合并(?:进主干|入主干)?之?[前后]"
                     r"|在途|待评审|评审中|\bOPEN\b|已开[^，。；|]{0,10}(?:未合|待)|只差标签|等标签|待挂标签")
MERGED = re.compile(r"已合并|已压缩合并|合并于|已合入|已入主干|已于[^，。；|]{0,16}合并|已随[^，。；|]{0,12}合并|已经合并|merged", re.I)
SETTLED = re.compile(r"已完成|已落地|已收口|\bdone\b", re.I)            # a table row that says so is not waiting on its PR
NEGATED = re.compile(r"(?:没有|未见|尚未出现|尚无|不再有|并无)[^，。；|]{0,12}$")
STATUS_LEAD = re.compile(r"(?P<word>已合并|已压缩合并|已合入|待合并|未合并|尚未合并|还没合并|在途|待评审|评审中)"
                         r"(?:的|有|为|是|见|：|:|\s|PR|规划仓库|代码仓库|规划|代码)*$")
LIST_GLUE = re.compile(r"^[\s、，,/和与及]*$")
PENDING_REACH = 16      # characters after a number within which a waiting word is taken to be about it
ASIDE = re.compile(r"\s*[（(][^（）()]{0,40}[）)]")     # a short bracketed aside right after a number
NATIVE_REPOS = ("rebate-android", "rebate-ios", "rebate-harmony")      # pages cite their main commits too
FOLLOW_UP = re.compile(r"^>\s*\[!(?:NOTE|IMPORTANT|TIP|WARNING)\]\s*后续进展")
COMMIT = re.compile(r"`([0-9a-f]{7,12})`")
BASELINE_WORD = re.compile(r"基线|主干|origin/main")
NOT_BASELINE = re.compile(r"新头|PR 头|分支|branch|本机|本地", re.I)
# A home directory with a real name in it; "<用户名>", "$USER" and the like are placeholders. The second
# form is how a project path is spelled inside tool temp directories ("-Users-<name>-…").
PERSONAL_PATH = re.compile(r"(?:/Users|/home)/(?![<{$…*]|\[)[^/\s`\"'）)]+/|-Users-[A-Za-z0-9._]+-|[A-Za-z]:\\\\Users\\\\")
ADDRESS = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
LOCAL_ADDRESSES = {"127.0.0.1", "0.0.0.0"}
VERSION_LEAD = re.compile(r"(?:[vV]|版本|version)\s*$", re.I)
PLAN_HINT = re.compile(r"规划|couli\b", re.I)
CODE_HINT = re.compile(r"代码仓|rebate-platform", re.I)


@dataclass(frozen=True)
class Finding:
    level: str      # ERROR | WARN
    check: str
    path: str       # relative to site/content
    line: int
    message: str


@dataclass
class Page:
    rel: str
    text: str
    front: Dict[str, str]
    body_start: int         # 1-based line number of the first body line
    lines: List[str]        # every line of the file
    unreadable: bool = False

    @property
    def name(self) -> str:
        return Path(self.rel).name

    @property
    def dated(self) -> Optional[str]:
        match = DATED.match(self.name)
        return "-".join(match.groups()) if match else None

    def body(self) -> Iterable[Tuple[int, str]]:
        """(line number, text) of body lines outside fenced code blocks.

        A fence closes on a line of the same character, at least as long, with nothing after it, so
        a four-backtick block that shows a three-backtick example stays one block.
        """
        fence: Optional[Tuple[str, int]] = None
        for number in range(self.body_start, len(self.lines) + 1):
            line = self.lines[number - 1]
            stripped = line.lstrip()
            run = re.match(r"(`{3,}|~{3,})", stripped)
            if fence is None:
                if run:
                    fence = (run.group(1)[0], len(run.group(1)))
                    continue
                yield number, line
            elif run and run.group(1)[0] == fence[0] and len(run.group(1)) >= fence[1] \
                    and stripped[len(run.group(1)):].strip() == "":
                fence = None


def front_value(raw: str) -> str:
    """A scalar the way YAML reads it: quotes stripped, a trailing ' # comment' dropped."""
    value = raw.strip()
    if len(value) >= 2 and value[0] in "'\"":
        end = value.find(value[0], 1)
        if end > 0:
            return value[1:end]
    return re.split(r"\s+#", value, maxsplit=1)[0].rstrip()


def parse_page(rel: str, text: str) -> Page:
    lines = [line.rstrip("\r") for line in text.lstrip("﻿").split("\n")]
    front: Dict[str, str] = {}
    body_start = 1
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                body_start = index + 2
                break
            pair = re.match(r"([A-Za-z_][\w-]*):\s*(.*)\Z", lines[index])      # top-level keys only
            if pair:
                front[pair.group(1)] = front_value(pair.group(2))
    return Page(rel, text, front, body_start, lines)


def page_url(rel: str) -> str:
    """Site URL of a content file, the way Hugo lowercases and prettifies it."""
    path = rel[:-3] if rel.endswith(".md") else rel
    if path.endswith("/_index") or path == "_index":
        path = path[: -len("_index")]
    url = "/" + path.strip("/").lower()
    return url if url.endswith("/") else url + "/"


def own_url(rel: str) -> str:
    return "/agents/" if rel == "AGENTS.md" else page_url(rel)


def site_key(target: str) -> str:
    """A link target as the key the URL sets use: no anchor or query, lower case, pages end in '/'."""
    path = target.split("#")[0].split("?")[0].lower()
    return path if path.endswith("/") or "." in Path(path).name else path + "/"


def load_pages(content: Path = CONTENT) -> List[Page]:
    """Every hand-written page. A file that vanished meanwhile is skipped; one that is not UTF-8 is kept
    and flagged, so a single bad file cannot switch the whole check off."""
    files: List[Path] = []
    for entry in HANDWRITTEN:
        target = content / entry
        if target.is_dir():
            files += sorted(target.rglob("*.md"))
        elif target.is_file():
            files.append(target)
    pages = []
    for path in files:
        rel = path.relative_to(content).as_posix()
        if rel in GENERATED_PAGES:
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        try:
            pages.append(parse_page(rel, raw.decode("utf-8")))
        except UnicodeDecodeError:
            page = parse_page(rel, raw.decode("utf-8", "replace"))
            page.unreadable = True
            pages.append(page)
    return pages


# ---------------------------------------------------------------- facts from outside the pages

def load_script(name: str, filename: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


@dataclass
class Facts:
    """What the checks compare the pages against; every part may be missing on a given machine."""
    merged_plan: Optional[Set[int]] = None       # PR numbers merged into the planning repository's remote main
    merged_code: Optional[Set[int]] = None
    known_urls: Optional[Set[str]] = None        # URLs of mirrored pages; None = cannot tell
    commit_on_main: Optional[object] = None      # callable(hash) -> True | False (exists, not on a main) | None (unknown)
    today: date = field(default_factory=date.today)
    mtimes: Optional[Dict[str, float]] = None    # rel -> modification time


COMMIT_CACHE: Dict[Tuple[str, Tuple[str, ...]], Optional[bool]] = {}


def merged_numbers(kb, repo, base: Optional[str] = None) -> Optional[Set[int]]:
    """Numbers of the pull requests merged into remote main after `base` (the migration boundary).

    None when it cannot be told: no remote main on this machine, or a boundary that is given but
    missing here — reading the whole history instead would count the old numbering as merged.
    """
    found = repo.ref() if repo.available else None
    if not found or found[0] == "HEAD":
        return None
    span = found[1]
    if base:
        if kb.git(repo.path, "cat-file", "-e", f"{base}^{{commit}}") is None:
            return None
        span = f"{base}..{found[1]}"
    log = kb.git_text(repo.path, "log", "--first-parent", "--format=%s", span, "--")
    if log is None:
        return None
    numbers = set()
    for title in log.split("\n"):
        match = re.search(r"\(#(\d+)\)\s*\Z", title) or re.match(r"Merge pull request #(\d+)\b", title)
        if match:
            numbers.add(int(match.group(1)))
    return numbers


def gather_facts(code_repo: Optional[str] = None) -> Facts:
    facts = Facts(today=date.today())
    try:
        kb = load_script("kanban", "kanban.py")
        plan = kb.Repo(kb.ROOT)
        code = kb.Repo(code_repo or os.environ.get("COULI_CODE_REPO") or kb.sibling("rebate-platform"))
        facts.merged_plan = merged_numbers(kb, plan, MIGRATION_BASE["plan"])
        facts.merged_code = merged_numbers(kb, code, MIGRATION_BASE["code"])
        natives = [kb.Repo(kb.sibling(name)) for name in NATIVE_REPOS]
        mains = [(repo, found[1]) for repo in (plan, code, *natives) for found in [repo.ref() if repo.available else None]
                 if found and found[0] != "HEAD"]
        heads = tuple(main for _, main in mains)

        def on_main(sha: str) -> Optional[bool]:
            if (sha, heads) not in COMMIT_CACHE:            # the answer only changes when a main moves
                exists = found = False
                for repo, main in mains:
                    if kb.git(repo.path, "cat-file", "-e", f"{sha}^{{commit}}") is None:
                        continue
                    exists = True
                    if kb.git(repo.path, "merge-base", "--is-ancestor", sha, main) is not None:
                        found = True
                        break
                COMMIT_CACHE[(sha, heads)] = True if found else False if exists else None
            return COMMIT_CACHE[(sha, heads)]

        facts.commit_on_main = on_main if mains else None
    except Exception:
        pass
    try:
        sync = load_script("sync_oink_docs", "sync-oink-docs.py")
        specs, sections, _ = sync.collect_doc_specs(sync.SyncOptions())
        urls = {sync.target_to_url(spec.target_rel) for spec in specs} | {sync.target_to_url(rel) for rel in sections}
        for section in MIRRORED:           # month folders and the like exist on disk once synced
            for path in (CONTENT / section).rglob("_index.md") if (CONTENT / section).is_dir() else []:
                urls.add(page_url(path.relative_to(CONTENT).as_posix()))
        facts.known_urls = {url.lower() for url in urls}
    except Exception:
        facts.known_urls = None
    return facts


# ---------------------------------------------------------------- checks

def check_front_matter(page: Page) -> List[Finding]:
    found = []
    if page.unreadable:
        found.append(Finding("ERROR", "front-matter", page.rel, 1, "文件不是 UTF-8 编码，读出来的内容不完整"))
    if not page.front.get("title"):
        found.append(Finding("ERROR", "front-matter", page.rel, 1, "缺 title"))
    if not page.front.get("description") and page.rel != "_index.md":
        found.append(Finding("WARN", "front-matter", page.rel, 1, "缺 description（栏目卡片、搜索摘要和 llms.txt 都要用）"))
    if page.dated:
        if not page.front.get("date"):
            found.append(Finding("ERROR", "front-matter", page.rel, 1, f"文件名带日期，front matter 缺 date: {page.dated}"))
        elif page.front["date"][:10] != page.dated:
            found.append(Finding("ERROR", "front-matter", page.rel, 1,
                                 f"date 写的是 {page.front['date'][:10]}，文件名是 {page.dated}"))
    return found


def check_status(page: Page, urls: Set[str], facts: Facts) -> List[Finding]:
    if not page.dated:
        return []
    status = page.front.get("doc_status")
    if status not in STATUSES:
        return [Finding("ERROR", "status", page.rel, 1,
                        "带日期的页面要在 front matter 写 doc_status：" + " / ".join(STATUSES)
                        + (f"（现在写的是 {status}）" if status else ""))]
    found = []
    if status == "已被取代":
        target = page.front.get("superseded_by", "")
        key = site_key(target) if target else ""
        mirrored = key.startswith(tuple(f"/{section}/" for section in MIRRORED))
        if not target:
            found.append(Finding("ERROR", "status", page.rel, 1, "doc_status 是已被取代，要用 superseded_by 写明取代它的页面"))
        elif key not in urls and not (mirrored and facts.known_urls is None):
            found.append(Finding("ERROR", "status", page.rel, 1, f"superseded_by 指向的页面不存在：{target}"))
        else:
            body = "\n".join(page.lines[page.body_start - 1:]).lower()
            if key.rstrip("/") not in body:
                found.append(Finding("WARN", "status", page.rel, 1, f"正文里没有出现取代它的页面链接 {target}，读者看不到去向"))
    if status == "现行" and facts.mtimes and page.rel in facts.mtimes:
        idle = (facts.today - date.fromtimestamp(facts.mtimes[page.rel])).days
        if idle > IDLE_DAYS:
            found.append(Finding("WARN", "idle", page.rel, 1,
                                 f"标着现行，但已 {idle} 天没有改动：核对后更新，或改成快照并在文首写后续进展"))
    return found


def check_required(page: Page) -> List[Finding]:
    if not page.rel.startswith(REQUIRED_DIRS) or page.name == "_index.md" or page.name in REQUIRED_EXEMPT:
        return []
    body = [line for _, line in page.body()]
    headings = [line for line in body if line.startswith("#")]
    found = []
    if not any("反向质疑" in line for line in headings):
        found.append(Finding("ERROR", "required", page.rel, page.body_start, "缺「反向质疑」一节（如果思路错了，最可能在哪翻车）"))
    if not any(re.search(r"证据边界|已实测|已真实运行", line) for line in headings):
        found.append(Finding("ERROR", "required", page.rel, page.body_start, "缺「证据边界：已实测 vs 仅静态推断」一节"))
    if not any(re.match(r">\s*\[!IMPORTANT\]", line) for line in body):
        found.append(Finding("WARN", "required", page.rel, page.body_start, "缺文首的结论提示块（> [!IMPORTANT]）"))
    if not any(re.match(r"\s*\|\s*:?-{3,}", line) for line in body):
        found.append(Finding("WARN", "required", page.rel, page.body_start, "没有对比表"))
    if not re.search(r"^\s*```mermaid", page.text, re.M):
        found.append(Finding("WARN", "required", page.rel, page.body_start, "没有 Mermaid 图"))
    return found


def has_follow_up(page: Page) -> bool:
    return any(FOLLOW_UP.match(line) for _, line in page.body())


def follow_up_lines(page: Page) -> Set[int]:
    """Line numbers inside the follow-up notes: each runs from its marker to the end of that quote block."""
    inside, numbers = False, set()
    for number, line in page.body():
        if FOLLOW_UP.match(line):
            inside = True
        elif inside and not line.lstrip().startswith(">"):
            inside = False
        if inside:
            numbers.add(number)
    return numbers


def says_pending(text: str) -> bool:
    """A waiting word that is not denied ("没有在途的 PR" is not a claim that one is in flight)."""
    return any(not NEGATED.search(text[:match.start()]) for match in PENDING.finditer(text))


def pr_claims(line: str) -> List[Tuple[int, str]]:
    """What a line says about each '#N' on it: 'pending', 'merged' or '' (nothing either way).

    Read per number, the way a person does: the words right after a number are about it
    ("#48 已于 12-03 合并，#1150 仍在途"), a status word right before one is about it too
    ("待合并的 #1150"), and a bare list shares the words that follow its last item
    ("#1148、#1151、#1153 只差标签"). A table row that names a single pull request is read whole.
    """
    claims: List[Tuple[int, str]] = []
    for segment in SEGMENT.split(line):
        refs = list(PR_REF.finditer(segment))
        statuses = [""] * len(refs)
        for index in range(len(refs) - 1, -1, -1):
            ref = refs[index]
            last = index == len(refs) - 1
            after = segment[ref.end(): len(segment) if last else refs[index + 1].start()]
            before = segment[refs[index - 1].end() if index else 0: ref.start()]
            if not last:                    # words that lead into the next number belong to that one
                lead_next = STATUS_LEAD.search(after)
                after = after[: lead_next.start()] if lead_next else after
            after = re.sub(r"^\]\([^)\s]*\)", "", after)       # "[#48](url) 待合并": the link target is not prose
            lead = STATUS_LEAD.search(before)
            merged_at = MERGED.search(after)
            # A waiting word counts only close to the number; further on, the sentence is about something else.
            pending_at = next((match for match in PENDING.finditer(after[:PENDING_REACH])
                               if not NEGATED.search(after[: match.start()])), None)
            if not pending_at:
                # "#1148（CT-06，26 张），截至 12-10 未合并": a bracketed aside right after the number
                # is not distance, so the reach is measured from where the aside ends.
                aside = ASIDE.match(after)
                rest = after[aside.end():] if aside else ""
                pending_at = next((match for match in PENDING.finditer(rest[:PENDING_REACH])
                                   if not NEGATED.search(rest[: match.start()])), None)
                if pending_at and merged_at and merged_at.start() >= aside.end():
                    merged_at = MERGED.search(rest)
            around_merged = re.search(r"(?:已随|已于|已经|已|随)[^，。；|#]{0,8}$", before) and re.match(r"[^，。；|#]{0,8}合并", after)
            if around_merged or (merged_at and (not pending_at or merged_at.start() < pending_at.start())):
                statuses[index] = "merged"
            elif pending_at:
                statuses[index] = "pending"
            elif lead:
                denied = NEGATED.search(before[: lead.start()])
                statuses[index] = "merged" if MERGED.search(lead.group("word")) else "" if denied else "pending"
            elif not last and LIST_GLUE.match(after):
                statuses[index] = statuses[index + 1]
            elif re.search(r"等[^，。；|#]{0,6}$", before) and re.match(r"[^，。；|#]{0,6}合并", after):
                statuses[index] = "pending"
        claims += [(int(ref.group(1)), status) for ref, status in zip(refs, statuses)]
    refs = list(PR_REF.finditer(line))
    if line.lstrip().startswith("|") and len(refs) == 1 and claims[0][1] == "" \
            and says_pending(line) and not MERGED.search(line) and not SETTLED.search(line):
        claims = [(claims[0][0], "pending")]
    return claims


def pr_repo(line: str, number: int, facts: Facts) -> Tuple[str, Optional[Set[int]]]:
    """Which repository a '#N' most likely means: the words on the line first, the size of the number otherwise."""
    plan, code = ("规划仓库", facts.merged_plan), ("代码仓库", facts.merged_code)
    says_plan, says_code = bool(PLAN_HINT.search(line)), bool(CODE_HINT.search(line))
    if says_plan != says_code:
        return plan if says_plan else code
    top = max(facts.merged_plan or {0})
    return plan if number <= top + 30 else code      # the two number ranges are far apart


def check_pending_prs(page: Page, facts: Facts) -> List[Finding]:
    if facts.merged_plan is None and facts.merged_code is None:
        return []
    frozen = page.front.get("doc_status") in ("快照", "已被取代")
    # A frozen page with a follow-up note keeps its body as written; the note itself is the part
    # that is kept current, so it is the part that gets checked.
    noted = follow_up_lines(page) if frozen else set()
    found = []
    for number, line in page.body():
        if FOLLOW_UP.match(line) or "#" not in line:
            continue
        if noted and number not in noted:
            continue
        in_note = number in noted
        seen = set()
        for pr, status in pr_claims(line):
            label, merged = pr_repo(line, pr, facts)
            if status == "pending" and merged is not None and pr in merged and pr not in seen:
                seen.add(pr)
                found.append(Finding(
                    "ERROR" if in_note or not frozen else "WARN", "pending-pr", page.rel, number,
                    f"写着 #{pr} 还没合并，但它已合并进{label}远端主干"
                    + ("：这一条在「后续进展」里，改成现状并更新「截至」日期" if in_note
                       else "：在文首补一段「后续进展」" if frozen else "：把这一处改成现状")))
    return found


def check_commits(page: Page, facts: Facts) -> List[Finding]:
    if facts.commit_on_main is None:
        return []
    found = []
    for number, line in page.body():
        if not BASELINE_WORD.search(line) or NOT_BASELINE.search(line):
            continue
        for sha in dict.fromkeys(COMMIT.findall(line)):
            if not re.search(r"[a-f]", sha) or not re.search(r"\d", sha):
                continue                        # a plain word or number, not a hash
            state = facts.commit_on_main(sha)
            if state is False:
                found.append(Finding("WARN", "commit", page.rel, number,
                                     f"基线提交 {sha} 不在任何远端主干上，读者核对不到；换成远端主干上的提交"))
            elif state is None:
                found.append(Finding("WARN", "commit", page.rel, number, f"规划、代码和原生仓库里都找不到提交 {sha}"))
    return found


def check_draft_age(page: Page, facts: Facts) -> List[Finding]:
    if page.front.get("draft", "").lower() != "true":
        return []
    written = page.front.get("date", "")[:10] or (page.dated or "")
    try:
        age = (facts.today - datetime.strptime(written, "%Y-%m-%d").date()).days
    except ValueError:
        return []
    if age <= DRAFT_DAYS:
        return []
    return [Finding("WARN", "draft-age", page.rel, 1,
                    f"draft: true 已经 {age} 天：内容已定稿、提案已合并就去掉草稿标记，否则它不会进正式构建和全文包")]


def check_links(page: Page, urls: Set[str], anchors: Dict[str, Set[str]], mirrored_known: bool) -> List[Finding]:
    found = []
    for number, line in page.body():
        for target in SITE_LINK.findall(re.sub(r"`[^`]*`", "", line)):
            path = target.split("#")[0].split("?")[0]
            anchor = target.partition("#")[2]
            key = site_key(target)
            if path.endswith(("/llms.txt", "/llms-full.txt", "/navigation.json", "/index.md", "/index.xml")) \
                    or path in ("/llms.txt", "/navigation.json"):
                continue                        # machine-readable outputs are built, not written
            if key not in urls:
                if not mirrored_known and key.startswith(tuple(f"/{section}/" for section in MIRRORED)):
                    continue
                found.append(Finding("ERROR", "link", page.rel, number, f"站内链接指向不存在的页面：{target}"))
            elif anchor and key in anchors and anchor not in anchors[key]:
                found.append(Finding("WARN", "link", page.rel, number, f"目标页没有这个锚点：{target}"))
    return found


def check_fields(page: Page) -> List[Finding]:
    found = []
    header = None
    for number, line in page.body():
        if line.lstrip().startswith("|"):
            if header is None:
                header = len([cell for cell in line.replace("\\|", "").strip().strip("|").split("|")])
            continue
        if line.strip() == "{.fields}" and header is not None and header >= 4:
            found.append(Finding("WARN", "fields", page.rel, number,
                                 f"{header} 列的表用了 {{.fields}}，会被拆成字段列表；对比表用 {{.wide}}"))
        header = None
    return found


def check_redline(page: Page) -> List[Finding]:
    """Front matter included: title and description go into section cards, search and llms.txt."""
    found = []
    for number, line in enumerate(page.lines, start=1):
        if PERSONAL_PATH.search(line):
            found.append(Finding("ERROR", "redline", page.rel, number, "写了个人本机的绝对路径；改用 ~ 或相对路径"))
        for match in ADDRESS.finditer(line):
            if match.group(0) in LOCAL_ADDRESSES or any(int(part) > 255 for part in match.groups()):
                continue
            if VERSION_LEAD.search(line[max(0, match.start() - 12): match.start()]):
                continue                        # "v1.2.3.4", "版本 1.2.3.4": a four-part version number
            found.append(Finding("ERROR", "redline", page.rel, number, "写了网络地址；公开仓库里不放真实地址"))
    return found


def run(pages: Optional[List[Page]] = None, facts: Optional[Facts] = None) -> List[Finding]:
    pages = load_pages() if pages is None else pages
    facts = gather_facts() if facts is None else facts
    if facts.mtimes is None:
        facts.mtimes = {}
        for page in pages:
            try:
                facts.mtimes[page.rel] = (CONTENT / page.rel).stat().st_mtime
            except OSError:
                pass
    own = {own_url(page.rel) for page in pages} | {"/"} | {page_url(rel) for rel in GENERATED_PAGES}
    statics = {"/" + path.relative_to(STATIC).as_posix().lower() for path in STATIC.rglob("*") if path.is_file()} \
        if STATIC.is_dir() else set()
    urls = own | statics | (facts.known_urls or set())
    anchors = {own_url(page.rel): set(ANCHOR.findall(page.text)) for page in pages}
    found: List[Finding] = []
    for page in pages:
        found += check_front_matter(page)
        found += check_status(page, urls, facts)
        found += check_required(page)
        found += check_pending_prs(page, facts)
        found += check_commits(page, facts)
        found += check_draft_age(page, facts)
        found += check_links(page, urls, anchors, facts.known_urls is not None)
        found += check_fields(page)
        found += check_redline(page)
    return sorted(dict.fromkeys(found), key=lambda item: (item.path, item.line, item.check, item.message))


def report(found: List[Finding]) -> List[str]:
    lines = [f"[devlog] {item.level}: {item.path}:{item.line} [{item.check}] {item.message}" for item in found]
    errors = sum(item.level == "ERROR" for item in found)
    lines.append(f"[devlog] {'FAIL' if errors else 'OK'}: {errors} 个错误，{len(found) - errors} 个提醒")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="把结果打印成 JSON")
    parser.add_argument("--code-repo", metavar="目录", help="代码仓库 rebate-platform 的路径（默认取同级目录，或 COULI_CODE_REPO）")
    args = parser.parse_args()
    found = run(facts=gather_facts(args.code_repo))
    if args.json:
        print(json.dumps([asdict(item) for item in found], ensure_ascii=False, indent=1))
    else:
        print("\n".join(report(found)))
    return 1 if any(item.level == "ERROR" for item in found) else 0


if __name__ == "__main__":
    sys.exit(main())
