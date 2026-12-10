#!/usr/bin/env python3
"""Generate the dev-lane overview page of the local OINK docs site.

The page is a view over sources that already exist; it stores no state of its own:
  - planning tables and the task ledger, read the way scripts/kanban.py reads them
    (remote main of both repositories, through git; no checkout is touched);
  - in-flight claims under the runs directory (couli-runs);
  - the orchestration freeze switches (FREEZE_POST_BETA / FREEZE_LANES_ALLOW);
  - how far this checkout is from the planning repository's remote main. The docs
    site mirrors the working tree, so a checkout that lags behind shows decisions
    that are no longer the latest merged ones; the page says so at the top.

Output: site/content/devlog/lanes.md (generated, gitignored; do not edit by hand).

Usage (from the repository root):
  python3 scripts/sync-dev-lanes.py              # fetch both remote mains, write the page
  python3 scripts/sync-dev-lanes.py --no-fetch   # use the commits this machine already has
  python3 scripts/sync-dev-lanes.py --stdout     # print the page instead of writing it
  python3 scripts/sync-dev-lanes.py --check      # report baseline drift; exit 1 when the
                                                 # mirror lags remote main or the page is missing

scripts/sync-oink-docs.py calls this on every sync and keeps the page fresh under --serve.
Requires Python >= 3.9, no third-party dependencies.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
PAGE = REPO_ROOT / "site" / "content" / "devlog" / "lanes.md"
MIRROR_SOURCES = ("规划", "docs", "design")      # what sync-oink-docs.py copies from the working tree
CHANGES_DIR = "docs/changes"
TZ = timezone(timedelta(hours=8))
RECENT_NOTICE = timedelta(hours=2)      # an announcement this fresh means somebody is working the lane
RECENT_DAYS = 7          # window of the "recently merged" table
RECENT_ROWS = 40         # and its cap; the rest is counted, not listed
DECISION_ROWS = 10
MISSING_ROWS = 20
DOC_ROWS = 30            # findings of the hand-written page check shown on the page
STAMP_PREFIX = "> 生成于 "   # the one line that changes on every run; ignored when comparing pages

ACTIVE = ("open", "in_progress", "blocked")
TASK_TITLE = re.compile(r"((?:CT|B1|B2|B3|F1|APP|HM|QA)-\d{2}[a-z]*|DSX-\d{2,3}[a-z]*)[：:\s]")
PR_SUFFIX = re.compile(r"\(#(\d+)\)\s*\Z")
CONVENTIONAL = re.compile(r"^[a-z]+(?:\([^)]*\))?[:：]\s*")        # "feat(agent): ", "fix: "
LEDGER_UPKEEP = re.compile(r"(?:chore\(ops\)|ops\(tasks\))")       # ledger bookkeeping, not work on a task
PULL_ADVICE = "git pull --no-rebase origin main"                    # merges remote main and moves origin/main with it
PR_MAX_AGE = 900          # seconds an open-PR list may be shown without a fresh answer from gh


def commit_task(title: str) -> str:
    """The ledger task a commit title names up front: 'B2-19c：…' or 'feat(agent): B3-03t …'; '' for bookkeeping."""
    if LEDGER_UPKEEP.match(title):
        return ""
    match = TASK_TITLE.match(CONVENTIONAL.sub("", title, count=1))
    return match.group(1) if match else ""


def load_script(name: str, filename: str):
    """Import a sibling script whose file name is not a module name."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


# ---------------------------------------------------------------- markdown helpers

def md_cell(text: object, limit: int = 0) -> str:
    """Text made safe for one table cell: one line, no pipes, no raw HTML, no shortcode openers."""
    value = re.sub(r"\s+", " ", "" if text is None else str(text)).strip()
    if limit and len(value) > limit:
        value = value[: limit - 1].rstrip() + "…"
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    value = value.replace("{{", "{ {").replace("}}", "} }")
    return value.replace("|", "\\|")


def table(header: List[str], rows: List[List[str]], css: str = "wide") -> List[str]:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    if css:
        lines.append("{." + css + "}")
    return lines


def stamp(seconds: Optional[int]) -> str:
    return datetime.fromtimestamp(seconds, TZ).strftime("%m-%d %H:%M") if seconds else "—"


def announced_lately(lane: Dict[str, object], now: datetime) -> bool:
    """Whether the lane's latest announcement is at most RECENT_NOTICE old (a lane can be worked on by another session)."""
    try:
        moment = datetime.strptime(str(lane.get("last_notice_at")), "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except ValueError:
        return False
    return timedelta(0) <= now - moment <= RECENT_NOTICE


def iso_stamp(text: object) -> str:
    """'12-05 10:25' from an ISO timestamp; the raw text when it cannot be read."""
    try:
        moment = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return md_cell(text) or "—"
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(TZ).strftime("%m-%d %H:%M")


def github_blob(web_url: Optional[str], path: str) -> Optional[str]:
    return f"{web_url}/blob/main/{urllib.parse.quote(path)}" if web_url else None


# ---------------------------------------------------------------- baseline drift

def baseline(kb, root: Path, remote: Optional[Tuple[str, str, int]]) -> Dict[str, object]:
    """How far the checkout the docs site mirrors is from the planning repository's remote main."""
    info: Dict[str, object] = {
        "head": kb.git_text(root, "rev-parse", "--short", "HEAD"),
        "branch": kb.git_text(root, "rev-parse", "--abbrev-ref", "HEAD"),
        "remote": None, "ahead": None, "behind": None, "missing_commits": [], "missing_changes": [],
        "dirty": len([line for line in (kb.git_text(root, "status", "--porcelain", "--", *MIRROR_SOURCES) or "").split("\n")
                      if line.strip()]),
    }
    if not remote or remote[0] == "HEAD":
        return info        # no remote main on this machine: nothing to compare against
    name, sha, when = remote
    info["remote"] = {"ref": name, "sha": sha[:7], "committed_at": when}
    counts = (kb.git_text(root, "rev-list", "--left-right", "--count", f"HEAD...{sha}") or "").split()
    if len(counts) == 2 and all(part.isdigit() for part in counts):
        info["ahead"], info["behind"] = int(counts[0]), int(counts[1])
    log = kb.git_text(root, "log", "--format=%h%x09%s", f"HEAD..{sha}", "--") or ""
    info["missing_commits"] = [tuple(line.split("\t", 1)) for line in log.split("\n") if "\t" in line]
    listing = kb.git(root, "ls-tree", "-z", "--name-only", sha, "--", CHANGES_DIR + "/") or b""
    merged = [name for name in listing.decode("utf-8", "replace").split("\0") if name.endswith(".md")]
    info["remote_changes"] = merged
    info["missing_changes"] = [name for name in merged if not (root / name).is_file()]
    return info


def drift_notes(base: Dict[str, object]) -> List[str]:
    """What the mirror shows beyond the merged baseline: not a fault, but the checkout is not 'level' then."""
    notes = []
    if base.get("ahead"):
        notes.append(f"本机有 {base['ahead']} 个提交还没有合并到远端主干，站内对应页面含未合并的内容")
    if base.get("dirty"):
        notes.append(f"镜像源目录里有 {base['dirty']} 个文件未提交")
    return notes


def drift_lines(base: Dict[str, object]) -> List[str]:
    """Plain-text findings about the mirror, for the CLI; empty when the checkout does not lag remote main."""
    lines = []
    behind = base.get("behind")
    if base.get("remote") is None:
        lines.append("本机没有规划仓库远端 main 的提交，无法判断文档站镜像是否落后")
    elif behind is None:
        lines.append("本机工作树与远端主干比较失败，无法判断文档站镜像是否落后")
    elif behind:
        missing = base["missing_changes"]
        lines.append(f"文档站镜像读的本机工作树落后远端主干 {behind} 个提交"
                     + (f"，缺 {len(missing)} 份已合并的变更记录：" + "、".join(Path(name).name for name in missing[:5])
                        if missing else ""))
    return lines


# ---------------------------------------------------------------- other sources

def freeze_state(orch: Path) -> Dict[str, object]:
    """The orchestration freeze switch and the lanes it still lets through."""
    switch = orch / "FREEZE_POST_BETA"
    allow = orch / "FREEZE_LANES_ALLOW"
    state: Dict[str, object] = {"known": orch.is_dir(), "on": switch.is_file(), "reason": "", "lanes": []}
    with contextlib.suppress(OSError):
        if switch.is_file():
            state["reason"] = switch.read_text(encoding="utf-8").strip().split("\n")[0]
        if allow.is_file():
            state["lanes"] = [line.strip() for line in allow.read_text(encoding="utf-8").split("\n")
                              if line.strip() and not line.lstrip().startswith("#")]
    return state


LANE_LIST = re.compile(r"^lanes=\(([^)]*)\)", re.M)
NOTICE_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \| (.+)$")
NOTICE_SENDER = re.compile(r"([^\s|*：:（(→]+)\s*→")
NOTICE_ROUTE = re.compile(r"([^：:|]{1,30}→[^：:|]{1,40})[：:]\s*(.+)\Z", re.S)
NOTICE_TAIL_BYTES = 400_000
NOTICE_ROWS = 8
# Applied in order; the text is first folded to half-width so full-width digits and letters cannot slip past.
FOLD = {ord(wide): chr(ord(wide) - 0xFEE0) for wide in
        "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ．／＠"}
MASKS = (
    (re.compile(r"(?i)\b(?:https?|wss?|ssh|ftp)://\S+"), "［网址已隐去］"),
    (re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])"), "［地址已隐去］"),
    (re.compile(r"(?i)(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){4,7}[0-9a-f]{1,4}(?![0-9a-f:])"), "［地址已隐去］"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "［邮箱已隐去］"),
    # a host name without a scheme, by top-level domain; file names (.sh .ts .md .yaml …) are not hosts
    (re.compile(r"(?i)(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
                r"(?:com|cn|net|org|io|wang|top|xyz|dev|cloud|site|info|cc|co|tech|vip|shop|ltd|store|online)"
                r"(?![\w-])(?:[:/]\S*)?"), "［网址已隐去］"),
    (re.compile(r"(?<!\d)1[3-9]\d(?:[ -]?\d{4}){2}(?!\d)"), "［号码已隐去］"),
    (re.compile(r"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                r"|AKIA[0-9A-Z]{16}|LTAI[0-9A-Za-z]{12,}|xox[baprs]-[A-Za-z0-9-]{10,})"), "［令牌已隐去］"),
)


def mask(text: str) -> str:
    """Addresses, links, contact details and tokens never reach the page, whatever a notice or a title says."""
    text = text.translate(FOLD)
    for pattern, label in MASKS:
        text = pattern.sub(label, text)
    return text


def read_epoch(path: Path) -> Optional[int]:
    try:
        value = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return int(value) if value.isdigit() else None


def session_alive(session: str) -> Optional[bool]:
    """Whether a lane's session process runs right now; None when that cannot be told."""
    try:
        # LC_ALL=C as in supervisor.sh: in a UTF-8 locale pgrep gives up on the first command line that
        # holds bytes it cannot decode, and this machine's paths are not ASCII.
        done = subprocess.run(["pgrep", "-f", "--", f"(--resume|--session-id) {session}"],
                              capture_output=True, timeout=10, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.returncode == 0 if done.returncode in (0, 1) else None


def orch_lanes(orch: Path, allow: List[str], frozen: bool, now: datetime) -> List[Dict[str, object]]:
    """The lanes the supervisor script knows, with what it recorded about each."""
    try:
        listing = LANE_LIST.search((orch / "supervisor.sh").read_text(encoding="utf-8"))
    except OSError:
        return []
    lanes = []
    for token in (listing.group(1).split() if listing else []):
        name, _, session = token.partition(":")
        if not name or not re.fullmatch(r"[0-9a-f]{6,}", session):
            continue
        kick = read_epoch(orch / ".supervisor" / f"{name}.kick")
        lanes.append({
            "name": name, "allowed": (name in allow) if frozen else True,
            "alive": session_alive(session), "seen": read_epoch(orch / ".supervisor" / f"{name}.seen"),
            # relaunch.sh: a kick time in the future keeps the supervisor from starting the lane until then
            "held_until": kick if kick and kick > now.timestamp() else None,
        })
    return lanes


def read_notices(runs: Path) -> List[Dict[str, str]]:
    """The newest entries of the announcement log, oldest first; only its tail is read."""
    path = runs / "B3-lane" / "notices.md"
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - NOTICE_TAIL_BYTES))
            text = handle.read().decode("utf-8", "replace")
    except OSError:
        return []
    lines = text.split("\n")[1 if size > NOTICE_TAIL_BYTES else 0:]
    return [notice for notice in map(parse_notice, lines) if notice]


def parse_notice(line: str) -> Optional[Dict[str, str]]:
    """One log line -> when, sender, route ('ops → 编排') and headline; None for anything else.

    Two layouts are in use: '时间 | **标题** | 发出方 → 接收方 | 正文' and '时间 | 发出方 → 接收方：标题…'.
    """
    match = NOTICE_LINE.match(line.rstrip())
    if not match:
        return None
    fields = [part.strip() for part in match.group(2).replace("**", "").split(" | ")]
    headline = fields[0].rstrip("|").strip()
    route = ""
    if len(fields) > 1 and "→" in fields[1] and len(fields[1]) <= 60:
        route = fields[1].rstrip("|").strip()
    else:
        inline = NOTICE_ROUTE.match(headline)
        if inline:
            route, headline = inline.group(1).strip(), inline.group(2).strip()
    sender = NOTICE_SENDER.search(route or headline)
    return {"when": match.group(1)[5:], "at": match.group(1), "sender": sender.group(1) if sender else "",
            "route": route, "headline": headline}


PR_CACHE: Dict[str, Tuple[List[Dict[str, object]], datetime]] = {}     # repository -> (open PRs, when gh answered)


def open_prs(web_url: Optional[str], query: bool, now: Optional[datetime] = None) -> Tuple[Optional[List[Dict[str, object]]], Optional[datetime]]:
    """Open pull requests of a repository through gh, with the time gh answered.

    (None, None) when there is no fresh answer: gh missing, logged out, offline, or the last good
    answer older than PR_MAX_AGE — a list that may have gone stale is not shown as the present.
    """
    now = now or datetime.now(TZ)
    slug = web_url.split("github.com/", 1)[1] if web_url and "github.com/" in web_url else None
    if not slug:
        return None, None
    if query:
        try:
            done = subprocess.run(
                ["gh", "pr", "list", "-R", slug, "--state", "open", "--limit", "60",
                 "--json", "number,title,createdAt,isDraft,labels"],
                capture_output=True, timeout=30, env={**os.environ, "GH_PROMPT_DISABLED": "1", "NO_COLOR": "1"})
            rows = json.loads(done.stdout.decode("utf-8", "replace")) if done.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired, ValueError):
            rows = None
        if isinstance(rows, list):
            PR_CACHE[slug] = ([{"number": row.get("number"), "title": str(row.get("title") or ""),
                                "created": str(row.get("createdAt") or ""), "draft": bool(row.get("isDraft")),
                                "labels": [str(label.get("name")) for label in row.get("labels") or []]}
                               for row in rows if isinstance(row, dict)], now)
    cached = PR_CACHE.get(slug)
    if not cached or (now - cached[1]).total_seconds() > PR_MAX_AGE:
        return None, None
    return cached


def code_log(kb, code, ref: str) -> List[Tuple[str, int, str]]:
    """(sha, commit time, title) of every first-parent commit on the code repository's main."""
    out = kb.git_text(code.path, "log", "--first-parent", "--format=%h%x09%ct%x09%s", ref, "--") or ""
    rows = []
    for line in out.split("\n"):
        parts = line.split("\t", 2)
        if len(parts) == 3 and parts[1].isdigit():
            rows.append((parts[0], int(parts[1]), parts[2]))
    return rows


def tidy_session(name: object) -> str:
    """A session name without this machine's host name in it ('orchestrator-<host>-97894' -> 'orchestrator-97894')."""
    text = "" if name is None else str(name)
    host = socket.gethostname().split(".")[0]
    return re.sub("-?" + re.escape(host), "", text, flags=re.I) if host else text


def claim_times(kb, runs: Path, ident: str) -> Tuple[str, str]:
    holder = kb.read_json(runs / "claims" / ident / "holder.json")
    return (iso_stamp(holder["acquired_at"]) if holder.get("acquired_at") else "—",
            iso_stamp(holder["heartbeat_at"]) if holder.get("heartbeat_at") else "—")


def site_urls(sync_options: object = None) -> Dict[str, str]:
    """Repository path -> docs-site URL for every mirrored page; empty when the sync script cannot say.

    `sync_options` are the options the running sync uses (archive mode, change window); the defaults
    otherwise. With the wrong ones a record outside the site would be linked, and one inside called absent.
    """
    try:
        sync = load_script("sync_oink_docs", "sync-oink-docs.py")
        specs = sync.collect_doc_specs(sync_options or sync.SyncOptions())[0]
        return {spec.source_rel: sync.target_to_url(spec.target_rel) for spec in specs}
    except Exception:
        return {}


def doc_health() -> Dict[str, object]:
    """What scripts/check-devlog.py finds in the hand-written pages, and the status each dated record declares."""
    try:
        lint = load_script("check_devlog", "check-devlog.py")
        pages = lint.load_pages()
        found = lint.run(pages, lint.gather_facts())
    except Exception as error:
        return {"error": f"{type(error).__name__}: {error}", "findings": [], "dated": []}
    url = lambda rel: "/agents/" if rel == "AGENTS.md" else lint.page_url(rel)
    return {
        "error": None,
        "findings": [{"level": item.level, "check": item.check, "path": item.path, "url": url(item.path),
                      "line": item.line, "message": item.message} for item in found],
        "dated": sorted(({"date": page.dated, "title": page.front.get("linkTitle") or page.front.get("title") or page.name,
                          "url": url(page.rel), "status": page.front.get("doc_status") or "",
                          "draft": page.front.get("draft", "").lower() == "true"} for page in pages if page.dated),
                        key=lambda row: row["date"], reverse=True),
    }


def change_title(text: str, fallback: str) -> str:
    for line in text.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


BOARDS: Dict[Tuple[str, str], object] = {}


def collect(code_repo: Optional[str] = None, runs_dir: Optional[str] = None, orch_dir: Optional[str] = None,
            fetch: bool = True, now: Optional[datetime] = None, sync_options: object = None) -> Dict[str, object]:
    """Everything the page shows, as plain data."""
    kb = load_script("kanban", "kanban.py")
    code_path = str(code_repo or os.environ.get("COULI_CODE_REPO") or kb.sibling("rebate-platform"))
    runs_path = str(runs_dir or os.environ.get("COULI_RUNS_DIR") or kb.sibling("couli-runs"))
    # One board per source pair for the life of the process: it rebuilds only when a source changed,
    # which keeps the once-a-minute refresh under --serve cheap.
    board = BOARDS.get((code_path, runs_path)) or BOARDS.setdefault((code_path, runs_path), kb.Board(code_path, runs_path, False))
    if fetch:
        board.fetch()
    data = board.get()
    now = now or datetime.now(TZ)
    plan_remote = board.plan.ref()
    base = baseline(kb, kb.ROOT, plan_remote)

    # ---- ledger entries, by the line of the 05 task they were split from
    inflight = kb.read_inflight(board.runs) if board.runs.is_dir() else {}
    subs = []
    for task in data["tasks"]:
        for entry in task["ledger"]:
            subs.append({**entry, "line": task["line"], "parent": task["id"]})
    # A dependency may be an entry no 05 task claims (an orphan); the whole ledger decides, not only the joined part.
    done_ids = ({entry["id"] for entry in data["ledger"]["entries"] if entry["status"] == "done"}
                | {entry["id"] for entry in subs if entry["state"] == "done"})
    known_ids = {entry["id"] for entry in data["ledger"]["entries"]} | {entry["id"] for entry in subs}
    void_ids = ({entry["id"] for entry in data["ledger"]["entries"] if entry["status"] == "void"}
                | {entry["id"] for entry in subs if entry["state"] == "void"}) - done_ids

    code_ref = board.code.ref() if board.code.available else None
    log = code_log(kb, board.code, code_ref[1]) if code_ref and code_ref[0] != "HEAD" else []
    last_merge: Dict[str, int] = {}
    for _, when, title in log:
        task = commit_task(title)
        if task:
            line = task.split("-")[0]
            last_merge[line] = max(last_merge.get(line, 0), when)

    lines = []
    for line in data["lines"]:
        mine = [entry for entry in subs if entry["line"] == line["id"] and entry["state"] != "void"]
        states = line["states"]
        lines.append({
            "id": line["id"], "name": line["name"], "total": line["total"],
            "merged": states.get("merged", 0), "in_progress": states.get("in_progress", 0),
            "todo": states.get("todo", 0), "planned": states.get("planned", 0),
            "parked": states.get("deferred", 0) + states.get("void", 0),
            "subs_done": sum(entry["state"] == "done" for entry in mine), "subs_total": len(mine),
            "subs_running": sum(entry["state"] == "in_progress" for entry in mine),
            "subs_todo": sum(entry["state"] == "todo" for entry in mine),
            "last_merge": last_merge.get(line["id"]),
        })

    running = []
    for entry in subs:
        if entry["state"] != "in_progress":
            continue
        claim = inflight.get(entry["id"], {})
        acquired, heartbeat = claim_times(kb, board.runs, entry["id"])
        running.append({"id": entry["id"], "line": entry["line"], "title": entry["title"], "step": entry.get("step") or "—",
                        "session": tidy_session(claim.get("session")) or None, "expired": bool(claim.get("expired")),
                        "acquired": acquired, "heartbeat": heartbeat})
    todo = []
    for entry in subs:
        if entry["state"] != "todo":
            continue
        deps = [{"id": dep, "done": dep in done_ids, "void": dep in void_ids, "known": dep in known_ids} for dep in entry["deps"]]
        todo.append({"id": entry["id"], "line": entry["line"], "title": entry["title"], "type": entry.get("type") or "—",
                     "deps": deps, "ready": all(dep["done"] for dep in deps),
                     # a dependency that was cancelled, or that the ledger does not have, will never be merged
                     "stuck": any(not dep["done"] and (dep["void"] or not dep["known"]) for dep in deps)})

    cutoff = int((now - timedelta(days=RECENT_DAYS)).timestamp())
    recent_all = [row for row in log if row[1] >= cutoff]
    recent = []
    for sha, when, title in recent_all:
        if LEDGER_UPKEEP.match(title):
            continue
        number = PR_SUFFIX.search(title)
        recent.append({"sha": sha, "when": when, "task": commit_task(title),
                       "title": PR_SUFFIX.sub("", title).strip(), "pr": int(number.group(1)) if number else None})

    # ---- latest decisions: change records on the planning repository's remote main
    urls = site_urls(sync_options)
    decisions = []
    web = board.plan.web_url()
    if base.get("remote"):
        names = sorted(base.get("remote_changes") or [], reverse=True)[:DECISION_ROWS]
        blobs = kb.cat_blobs(kb.ROOT, plan_remote[1], names)
        # The table's titles come from remote main; a local copy that differs (older, or edited and not
        # merged) must not be offered as "the" record.
        changed = kb.git(kb.ROOT, "diff", "--name-only", "-z", plan_remote[1], "--", *names) if names else b""
        differs = None if changed is None else {name for name in changed.decode("utf-8", "replace").split("\0") if name}
        for name in names:
            day = re.match(r"(\d{4})(\d{2})(\d{2})-", Path(name).name)
            local = (kb.ROOT / name).is_file()
            decisions.append({
                "path": name, "date": "-".join(day.groups()) if day else "—",
                "title": change_title(blobs.get(name, ""), Path(name).stem),
                "local": local, "site": urls.get(name) if local else None, "github": github_blob(web, name),
                "same": local and differs is not None and name not in differs,
            })

    owner_open: Dict[str, int] = {}
    for item in data["open_items"]:
        if (item["kind"] == "decision" and item["status"] in ACTIVE and not item.get("same_as")
                and str(item.get("owner") or "").startswith("负责人")):
            owner_open[item["group"]] = owner_open.get(item["group"], 0) + 1

    sources = data["sources"]
    metrics = data["ledger"]["metrics"]
    orch = Path(orch_dir or os.environ.get("COULI_ORCH_DIR") or Path.home() / "couli-orch")
    freeze = freeze_state(orch)
    notices = read_notices(board.runs)
    last_notice: Dict[str, Dict[str, str]] = {}
    for notice in notices:
        last_notice[notice["sender"].lower()] = notice
    orch_rows = orch_lanes(orch, freeze["lanes"], bool(freeze["on"]), now)
    for lane in orch_rows:
        latest = last_notice.get(lane["name"].lower()) or {}
        lane["last_notice"] = latest.get("when")
        lane["last_notice_at"] = latest.get("at")
    code_web = sources["ledger"].get("web_url")
    return {
        "generated_at": now, "planning": sources["planning"], "ledger": sources["ledger"],
        "runs_available": sources["runs"]["available"], "spec_ref": sources.get("spec_ref") or {},
        "fetched_at": sources["planning"].get("fetched_at"),
        "baseline": base, "freeze": freeze, "orch_lanes": orch_rows, "notices": notices[-NOTICE_ROWS:][::-1],
        "code_prs": open_prs(code_web, fetch, now), "plan_prs": open_prs(web, fetch, now), "docs": doc_health(),
        "lines": lines, "running": running, "todo": todo,
        "recent": recent, "recent_chores": len(recent_all) - len(recent),
        "decisions": decisions, "decision_urls": urls, "owner_open": owner_open,
        "operations": metrics.get("operations"), "acceptance": metrics.get("acceptance"),
        "warnings": list(data["warnings"]), "code_web": sources["ledger"].get("web_url"), "plan_web": web,
    }


# ---------------------------------------------------------------- page

FRONT_MATTER = """---
title: 开发线总览（自动生成）
linkTitle: 开发线总览
description: 各开发线的任务进度、在途与待开工任务、近期合并、最新决定，以及本站镜像是否落后远端主干；由脚本从工程台账、在途状态与远端主干生成。
weight: 5
generated_by: scripts/sync-dev-lanes.py
search_keywords: [开发线, 在途, 台账, 进度, 冻结, 放行, 基线, lanes]
---
"""

FREEZE_SOURCE = "docs/changes/20261202-首单闭环聚焦与冻结.md"


def link(label: str, site: Optional[str], github: Optional[str]) -> str:
    target = site or github
    if not target:
        return label
    return "[" + label.replace("[", "\\[").replace("]", "\\]") + f"]({target})"      # a bracket in a title must not end the label


def render(data: Dict[str, object]) -> str:
    base = data["baseline"]
    remote = base.get("remote")
    urls = data.get("decision_urls") or {}
    out: List[str] = [FRONT_MATTER]

    out += [
        "> [!NOTE] 本页由 `scripts/sync-dev-lanes.py` 生成，不要手改",
        STAMP_PREFIX + data["generated_at"].strftime("%Y-%m-%d %H:%M")
        + (f"，远端主干拉取于 {data['fetched_at']}" if data.get("fetched_at") else "，本次没有拉取远端")
        + "。",
        "> 这是一张视图，不是状态的来源：任务状态以代码仓库 `ops/tasks/` 台账为准，在途以运行目录的认领为准，"
        "决定以规划仓库已合并的 `docs/changes/` 与 `规划/` 为准。",
        "",
    ]

    behind = base.get("behind")
    if remote is None:
        out += ["> [!WARNING] 无法判断本站镜像是否落后",
                "> 本机没有规划仓库远端 `main` 的提交。`/plan/`、`/decisions/`、`/design/` 读的是本机工作树，可能落后或含未合并内容。", ""]
    elif behind:
        out += [f"> [!WARNING] 本站镜像落后远端主干 {behind} 个提交",
                "> `/plan/`、`/decisions/`、`/design/` 读的是本机工作树，下面这些已合并的提交还不在本机，"
                "站内对应页面是旧文字："]
        commits = base["missing_commits"]
        out += [f"> - `{sha}` {md_cell(title, 110)}" for sha, title in commits[:MISSING_ROWS]]
        if len(commits) > MISSING_ROWS:
            out.append(f"> - 另有 {len(commits) - MISSING_ROWS} 个提交未列出")
        if base["missing_changes"]:
            out.append("> ")
            out.append("> 站内缺的已合并变更记录：" + "、".join(f"`{Path(name).name}`" for name in base["missing_changes"]) + "。")
        out += ["> ", f"> 处理：在规划仓库把远端主干合进本机分支（`{PULL_ADVICE}`），文档站会自动重新同步。", ""]

    for text in data["warnings"]:
        out += ["> [!CAUTION] 数据源告警", "> " + md_cell(text), ""]

    # ---- baseline
    planning, ledger, spec = data["planning"], data["ledger"], data["spec_ref"]
    rows = []
    if remote:
        rows.append(["规划仓库远端主干", f"`{remote['sha']}`，提交于 {stamp(remote['committed_at'])}"])
    drift = "与远端主干一致" if behind == 0 and base.get("ahead") == 0 else (
        f"落后 {behind} 个提交，领先 {base.get('ahead')} 个提交" if behind is not None else "无法比较")
    rows.append(["本机规划工作树（本站镜像的来源）",
                 f"`{base.get('head') or '—'}`（{md_cell(base.get('branch') or '—')}），{drift}"
                 + (f"，另有 {base['dirty']} 个文件未提交" if base.get("dirty") else "")])
    if ledger.get("available"):
        rows.append(["代码仓库远端主干", f"`{ledger.get('sha')}`，提交于 {ledger.get('committed_at')}"
                     + (f"（{md_cell(ledger['note'])}）" if ledger.get("note") else "")])
        if spec.get("sha"):
            lag = spec.get("behind")
            rows.append(["代码仓库对齐到的规划版本（`SPEC_REF`）",
                         f"`{spec['sha']}`，" + ("与规划主干一致" if lag == 0 else f"落后规划主干 {lag} 个提交" if lag else "落后情况未知")])
    else:
        rows.append(["代码仓库", "没有读到工程台账，开发状态未知"])
    rows.append(["在途状态", "已读取运行目录的认领与状态文件" if data["runs_available"] else "没有读到运行目录，在途情况未知"])
    operations, acceptance = data.get("operations"), data.get("acceptance")
    if operations:
        rows.append(["接口实现", f"{operations['total'] - operations['planned']} / {operations['total']} 个已实现（其余仍标 `planned`）"])
    if acceptance is not None:
        rows.append(["验收记录", f"{acceptance.get('passed', 0)} / {acceptance.get('rows', 0)} 条通过"
                     if acceptance.get("exists") else "代码仓库主干上还没有验收记录文件（0 条）"])
    out += ["## 基线 {#baseline}", "", *table(["项目", "现状"], rows, "fields"), ""]

    # ---- freeze
    freeze = data["freeze"]
    out += ["## 冻结与放行 {#freeze}", ""]
    if not freeze["known"]:
        out += ["本机没有编排目录，读不到冻结开关。", ""]
    elif freeze["on"]:
        lanes = "、".join(f"`{md_cell(name)}`" for name in freeze["lanes"]) or "（名单为空）"
        out += [f"冻结开关**开着**，编排只拉起放行名单里的线：{lanes}。", ""]
        if freeze["reason"]:
            out += ["> " + md_cell(freeze["reason"]), ""]
        out += ["放行范围与刹车规则见 " + link("首单闭环聚焦与冻结", urls.get(FREEZE_SOURCE), github_blob(data.get("plan_web"), FREEZE_SOURCE))
                + "；解冻只由负责人决定。", ""]
    else:
        out += ["冻结开关**没有打开**，编排按常规拉起各线。", ""]

    # ---- orchestration lanes
    out += ["## 编排线现状 {#orch-lanes}", ""]
    if data["orch_lanes"]:
        rows = []
        elsewhere = 0       # lanes whose registered session is gone but which announced something lately
        for lane in data["orch_lanes"]:
            alive = {True: "**在跑**", False: "没在跑", None: "查不到"}[lane["alive"]]
            if lane["alive"] is False and announced_lately(lane, data["generated_at"]):
                alive, elsewhere = "登记的会话没在跑，近 2 小时有公告", elsewhere + 1
            hold = ("长期停放" if lane["held_until"] and lane["held_until"] - data["generated_at"].timestamp() > 365 * 86400
                    else f"暂停到 {stamp(lane['held_until'])}" if lane["held_until"] else "到点可拉起")
            rows.append([f"`{md_cell(lane['name'])}`", "放行" if lane["allowed"] else "冻结", alive,
                         stamp(lane["seen"]), hold if lane["allowed"] else "—", md_cell(lane["last_notice"] or "—")])
        running_now = sum(lane["alive"] is True for lane in data["orch_lanes"])
        out += [f"编排登记了 {len(data['orch_lanes'])} 条线，其中 {running_now} 条登记的会话在跑。"
                + (f"另有 {elsewhere} 条线近 2 小时内发过公告：它们由别的会话在推进，「会话进程」一列只认拉起脚本登记的那个会话。"
                   if elsewhere else "")
                + "「上次在跑」是自动拉起守护最后一次看到该会话进程的时间；「最近公告」只统计公告日志末尾一段。", "",
                *table(["线", "冻结期", "会话进程", "上次在跑", "自动拉起", "最近公告"], rows), ""]
    else:
        out += ["本机没有读到编排的开发线清单。", ""]

    # ---- open pull requests
    out += ["## 在途 PR {#open-prs}", ""]
    for label, web, answer in (("代码仓库", data.get("code_web"), data.get("code_prs")),
                               ("规划仓库", data.get("plan_web"), data.get("plan_prs"))):
        prs, asked = answer if isinstance(answer, tuple) else (answer, None)
        when = f"（查询于 {asked.strftime('%H:%M')}）" if asked else ""
        if prs is None:
            out += [f"{label}：没有查到最新的列表（需要本机已登录 `gh` 且联网；超过 {PR_MAX_AGE // 60} 分钟没有新结果就不再显示旧的）。", ""]
        elif not prs:
            out += [f"{label}：没有打开的 PR{when}。", ""]
        else:
            rows = [[f"[#{pr['number']}]({web}/pull/{pr['number']})", md_cell(mask(pr["title"]), 90), iso_stamp(pr["created"]),
                     "、".join(f"`{md_cell(name)}`" for name in pr["labels"]) or "—", "草稿" if pr["draft"] else "—"]
                    for pr in sorted(prs, key=lambda pr: pr["number"] or 0)]
            out += [f"{label}有 {len(prs)} 个打开的 PR{when}：", "", *table(["PR", "标题", "创建于", "标签", "草稿"], rows), ""]

    # ---- notices
    out += ["## 最近公告 {#notices}", ""]
    if data["notices"]:
        rows = [[item["when"], md_cell(item["route"] or item["sender"] or "—", 40), md_cell(mask(item["headline"]), 130)]
                for item in data["notices"]]
        out += ["各线与编排之间的公告日志，最新在前；只列标题的前一段，网址、地址与联系方式已隐去，全文在运行目录的公告日志里。", "",
                *table(["时间", "发出方 → 接收方", "标题"], rows), ""]
    else:
        out += ["没有读到公告日志。", ""]

    # ---- lines
    rows = []
    for line in data["lines"]:
        rows.append([
            f"**{line['id']}**", md_cell(line["name"]), str(line["total"]), str(line["merged"]), str(line["in_progress"]),
            str(line["todo"]), str(line["planned"]), str(line["parked"]),
            f"{line['subs_done']} / {line['subs_total']}" if line["subs_total"] else "—",
            str(line["subs_running"]), str(line["subs_todo"]), stamp(line["last_merge"]),
        ])
    out += [
        "## 各线进度 {#lines}", "",
        "规划任务取自 `规划/05` 任务表；台账拆分取自代码仓库 `ops/tasks/`。台账不记录一个任务是否已拆完，"
        "所以「已合并」只表示已拆出的子任务都合并了。", "",
        *table(["线", "名称", "规划任务", "已合并", "进行中", "待开工", "未拆入台账", "远期 / 作废",
                "台账子任务（已合并 / 总数）", "在途", "台账待开工", "最近一次合并"], rows), "",
    ]

    # ---- running
    out += ["## 在途任务 {#inflight}", ""]
    if data["running"]:
        rows = [[f"`{item['id']}`", item["line"], md_cell(item["title"], 70), md_cell(item["step"]),
                 md_cell(item["session"] or "—"), item["acquired"],
                 item["heartbeat"] + ("（已过期）" if item["expired"] else "")] for item in data["running"]]
        out += [*table(["任务", "线", "标题", "步骤", "会话", "认领于", "最近心跳"], rows), ""]
        if any(item["expired"] for item in data["running"]):
            out += ["认领过期表示那个会话已停止续期，任务没有人在做，其他会话可以接手。", ""]
    else:
        out += ["现在没有会话认领任务。", ""]

    # ---- todo
    out += ["## 台账里待开工的任务 {#todo}", ""]
    if data["todo"]:
        rows = []
        for item in data["todo"]:
            deps = "、".join(
                f"`{dep['id']}`" if dep["done"] else f"**`{dep['id']}`**"
                + ("（已作废）" if dep.get("void") else "" if dep.get("known", True) else "（台账里没有）")
                for dep in item["deps"]) or "—"
            rows.append([f"`{item['id']}`", item["line"], md_cell(item["type"]), md_cell(item["title"], 70), deps,
                         "可开工" if item["ready"] else "**卡住，要改依赖**" if item.get("stuck") else "等依赖"])
        ready = sum(item["ready"] for item in data["todo"])
        stuck = sum(bool(item.get("stuck")) for item in data["todo"])
        out += [f"共 {len(data['todo'])} 个，其中 {ready} 个依赖已齐" + (f"，{stuck} 个卡在不会再合并的依赖上" if stuck else "")
                + "。加粗的依赖还没有合并；标了「已作废」或「台账里没有」的不会再合并，要改依赖。"
                "冻结期内是否开工看放行范围，不看这张表。", "",
                *table(["任务", "线", "类型", "标题", "依赖", "依赖情况"], rows), ""]
    else:
        out += ["台账里没有待开工的任务。", ""]

    # ---- recent merges
    out += [f"## 近 {RECENT_DAYS} 天合并到代码仓库主干 {{#merged}}", ""]
    if data["recent"]:
        rows = []
        for item in data["recent"][:RECENT_ROWS]:
            pr = (f"[#{item['pr']}]({data['code_web']}/pull/{item['pr']})" if item["pr"] and data.get("code_web")
                  else f"#{item['pr']}" if item["pr"] else "—")
            rows.append([stamp(item["when"]), f"`{item['task']}`" if item["task"] else "—", md_cell(item["title"], 90), pr])
        out += [*table(["合并时间", "任务", "标题", "PR"], rows), ""]
        rest = len(data["recent"]) - RECENT_ROWS
        tail = []
        if rest > 0:
            tail.append(f"另有 {rest} 个提交未列出")
        if data["recent_chores"]:
            tail.append(f"同期还有 {data['recent_chores']} 个台账维护提交（`chore(ops)`）没有列在表里")
        if tail:
            out += ["；".join(tail) + "。", ""]
    else:
        out += [f"近 {RECENT_DAYS} 天没有功能提交合并到主干"
                + (f"（只有 {data['recent_chores']} 个台账维护提交）" if data["recent_chores"] else "") + "。", ""]

    # ---- decisions
    out += ["## 最新决定 {#decisions}", "",
            "取自规划仓库远端主干的 `docs/changes/`，按日期倒序。这里只列标题，正文与取值以变更记录和 `规划/08` 为准。", ""]
    if data["decisions"]:
        rows = []
        for item in data["decisions"]:
            same = item.get("same", True)
            # a local copy that differs from the merged record is not linked: the title on this row is remote main's
            rows.append([item["date"], link(md_cell(item["title"], 80), item["site"] if same else None, item["github"]),
                         "**本机缺这份文件，本站没有**" if not item["local"]
                         else "**站内是本机版本，与远端主干不同**" if not same and item["site"]
                         else "**本机文件与远端主干不同**（不在本站收录范围）" if not same
                         else "已同步" if item["site"] else "本机有文件，但不在本站收录范围"])
        out += [*table(["日期", "变更记录", "本站镜像"], rows), ""]
    else:
        out += ["没有读到远端主干上的变更记录。", ""]

    # ---- owner decisions
    out += ["## 等负责人拍板或确认 {#owner-open}", ""]
    total = sum(data["owner_open"].values())
    if total:
        rows = [[md_cell(group), str(count)] for group, count in sorted(data["owner_open"].items())]
        out += [f"规划文档里还有 {total} 项写着等负责人拍板或确认（都已有默认做法，不阻塞开发）。"
                "逐项内容用看板看：`python3 scripts/kanban.py`。", "",
                *table(["出处", "项数"], rows, "fields"), ""]
    else:
        out += ["规划文档里没有等负责人拍板的事项。", ""]

    # ---- health of the hand-written pages
    docs = data.get("docs") or {"error": "没有运行", "findings": [], "dated": []}
    out += ["## 开发文档体检 {#doc-health}", ""]
    if docs["error"]:
        out += [f"这次没能检查手写页面（{md_cell(docs['error'], 120)}）。", ""]
    else:
        errors = sum(item["level"] == "ERROR" for item in docs["findings"])
        notes = len(docs["findings"]) - errors
        out += ["`scripts/check-devlog.py` 检查手写页面里脚本能判定的问题：写成未合并但已合并的 PR、不在远端主干上的基线提交、"
                "缺少的强制区、失效的站内链接、放了太久的草稿、公开库不该出现的路径与地址。", ""]
        if docs["findings"]:
            rows = [["**错误**" if item["level"] == "ERROR" else "提醒", f"[{md_cell(item['path'])}]({item['url']})", str(item["line"]),
                     md_cell(item["message"], 120)] for item in docs["findings"][:DOC_ROWS]]
            out += [f"现在有 {errors} 个错误、{notes} 个提醒：", "", *table(["级别", "页面", "行", "问题"], rows), ""]
            if len(docs["findings"]) > DOC_ROWS:
                out += [f"另有 {len(docs['findings']) - DOC_ROWS} 条没有列出，运行 `python3 scripts/check-devlog.py` 看全部。", ""]
        else:
            out += ["现在没有查出问题。", ""]
        if docs["dated"]:
            rows = [[row["date"], f"[{md_cell(row['title'], 60)}]({row['url']})", md_cell(row["status"]) or "**没有写**",
                     "草稿" if row["draft"] else "—"] for row in docs["dated"]]
            out += ["带日期的记录各自声明的状态（现行的要保持与现状一致；快照不改正文，后来的变化写在文首的「后续进展」里）：", "",
                    *table(["日期", "页面", "状态", "草稿"], rows), ""]

    out += [
        "## 口径 {#notes}", "",
        "- 两个仓库都读远端主干，不读本机检出的分支；只有「本机规划工作树」一行和文首的落后提示说的是本机。",
        "- 「在途」只对台账里仍是待开工的任务生效：有会话认领，或状态文件已离开排队。合并后遗留的状态文件不计。",
        "- 开发线的放行名单在编排目录里，不在仓库里；本页只读取、不修改。",
        "- 本页随 `python3 scripts/sync-oink-docs.py` 的每次同步重新生成；`--serve` 运行期间约每分钟刷新一次。",
        "",
    ]
    return "\n".join(out)


def same_page(old: str, new: str) -> bool:
    """Equal apart from the generation-time line, so an unchanged state does not rewrite the file."""
    strip = lambda text: [line for line in text.split("\n") if not line.startswith(STAMP_PREFIX)]
    return strip(old) == strip(new)


def write_page(content: str, dest: Path = PAGE) -> bool:
    """Write atomically; False when the page already says the same thing."""
    with contextlib.suppress(OSError):
        if same_page(dest.read_text(encoding="utf-8"), content):
            return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", suffix=".md", dir=str(dest.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, dest)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise
    return True


def refresh(fetch: bool = True, dest: Path = PAGE, **sources) -> Tuple[bool, Dict[str, object]]:   # sources: collect()'s keywords
    """Collect, render, write. Returns (page rewritten, data)."""
    data = collect(fetch=fetch, **sources)
    return write_page(render(data), dest), data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--code-repo", metavar="目录", help="代码仓库 rebate-platform 的路径（默认取规划仓库的同级目录，或环境变量 COULI_CODE_REPO）")
    parser.add_argument("--runs-dir", metavar="目录", help="运行目录 couli-runs 的路径（默认同级目录，或 COULI_RUNS_DIR）")
    parser.add_argument("--orch-dir", metavar="目录", help="编排目录（默认 ~/couli-orch，或 COULI_ORCH_DIR）")
    parser.add_argument("--no-fetch", action="store_true", help="不拉取远端，只用本机已有的提交")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stdout", action="store_true", help="把页面打印出来，不写文件")
    mode.add_argument("--check", action="store_true", help="只报告镜像是否落后远端主干、页面是否存在；有问题时退出码为 1")
    args = parser.parse_args()
    sources = {"code_repo": args.code_repo, "runs_dir": args.runs_dir, "orch_dir": args.orch_dir}

    if args.check:
        kb = load_script("kanban", "kanban.py")
        repo = kb.Repo(kb.ROOT)
        if not args.no_fetch:
            repo.fetch()
        base = baseline(kb, kb.ROOT, repo.ref())
        problems, notes = drift_lines(base), drift_notes(base)
        if not PAGE.is_file():
            problems.append("开发线总览页还没有生成：运行 python3 scripts/sync-dev-lanes.py")
        for text in problems:
            print(f"[lanes] WARN: {text}")
        for text in notes:
            print(f"[lanes] NOTE: {text}")
        if not problems:
            print("[lanes] OK: 本机规划工作树" + ("不落后远端主干" if notes else "与远端主干一致") + "，开发线总览页已生成")
        return 1 if problems else 0

    data = collect(fetch=not args.no_fetch, **sources)
    content = render(data)
    if args.stdout:
        sys.stdout.write(content)
        return 0
    changed = write_page(content)
    print(f"[lanes] {'已更新' if changed else '无变化'}：{PAGE.relative_to(REPO_ROOT)}"
          f"（在途 {len(data['running'])}，待开工 {len(data['todo'])}，近 {RECENT_DAYS} 天合并 {len(data['recent'])}）")
    for text in drift_lines(data["baseline"]):
        print(f"[lanes] WARN: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
