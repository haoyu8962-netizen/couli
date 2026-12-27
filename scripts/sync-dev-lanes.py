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
import ipaddress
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
OWNER_PAGE = "now.md"     # next to PAGE: the one page the owner reads
OWNER_DATA = REPO_ROOT / "site" / "data" / "owner.json"     # what waits on the owner, and the steps to the first order
OWNER_MAX = 5
MIRROR_SOURCES = ("规划", "docs", "design")      # what sync-oink-docs.py copies from the working tree
CHANGES_DIR = "docs/changes"
TZ = timezone(timedelta(hours=8))
RECENT_NOTICE = timedelta(hours=2)      # an announcement this fresh means somebody is working the lane
RECENT_DAYS = 7          # window of the "recently merged" table
RECENT_ROWS = 40         # and its cap; the rest is counted, not listed
DECISION_ROWS = 10
OWNER_ROWS = 20          # decisions waiting on the owner that are listed; the rest is counted
MISSING_ROWS = 20
DOC_ROWS = 30            # findings of the hand-written page check shown on the page
STAMP_PREFIX = "> 生成于 "   # only clock values on this line are ignored

ACTIVE = ("open", "in_progress", "blocked")
PULL_ADVICE = "git pull --no-rebase origin main"                    # merges remote main and moves origin/main with it
PR_LIMIT = 60
PR_MAX_AGE = 900          # seconds an open-PR list may be shown without a fresh answer from gh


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


def commit_task(title: str) -> str:
    return load_script("kanban", "kanban.py").commit_task(title)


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
        lines.append("{" + " ".join("." + name for name in css.split()) + "}")      # "wide compact" -> {.wide .compact}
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


def short_ipv6(match: "re.Match[str]") -> str:
    """An IPv6 match (the short form, or the full one) is masked when the standard library reads it as an address
    and it holds a group.

    Full-width colons are folded to ASCII only for this test; the page keeps the text as written. A bare "::"
    holds no group and stays. Two words made only of the hex letters a to f around "::" (a::b, face::add) are
    valid addresses and are masked on purpose, since they cannot be told apart from one.
    """
    found = match.group(0)
    try:
        ipaddress.IPv6Address(found.replace("：", ":"))
    except ValueError:
        return found
    return "［地址已隐去］" if re.search(r"(?i)[0-9a-f]", found) else found


# Where a link ends: at white space, or at the Chinese or full-width punctuation that closes the clause it stands
# in. Chinese text has no spaces, so a link that ran to the next one would take the rest of the sentence with it.
# A link also ends at a backtick and before a "**" or "~~" that closes it (LINK_PATH), so that the Markdown around it
# stays closed; one followed by a letter or digit ("https://**x.example.com", "/a**b**") is inside the link.
LINK_END = r"\s，。；：！？、（）【】《》「」『』“”‘’`"
LINK_PATH = r"(?:(?!(?:\*\*|~~)(?![A-Za-z0-9]))[^" + LINK_END + r"])"
HOST_LEAD = r"(?i)(?<![a-z0-9.-])(?<![a-z0-9]_)"
HOST_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
HOST_TAIL = r"(?![a-z0-9-]|_[a-z0-9])(?!\.[a-z0-9])(?:[:/]" + LINK_PATH + r"*)?"
# Suffixes a host is recognised by with two labels or more ("example.com", "api.example.cn").
SUFFIXES = "com|cn|net|org|io|wang|top|xyz|dev|cloud|site|info|cc|co|tech|vip|shop|ltd|store|online"
# Country codes and rarer generic suffixes: only with three labels or more ("shop.example.de"), because with two
# they are everyday names in code and prose ("i18n.de", "zh.tw", "index.club"). Left out whatever the number of
# labels: suffixes that are file extensions or property names in this project's own text, such as app
# (com.couli.app, worker.app, Xcode.app), pro (proguard-rules.pro), ai, pub, biz, red, tv, and the country codes
# that double as such names (br ca tr th pt es ch se fi il ie ro ua).
RARE_SUFFIXES = "de|fr|jp|uk|eu|ru|kr|tw|hk|sg|nl|au|nz|za|mx|ae|vn|ph|cz|dk|hu|gr|icu|club|mobi|asia|wiki|ren|kim"


def hidden_link(match: "re.Match[str]") -> str:
    """The label for a link, with the closing punctuation the match ran into put back: "(见 example.com/a)." keeps ").".

    A Markdown closer it ran into (*, _, ~) is put back the same way.
    """
    found = match.group(0)
    return "［网址已隐去］" + found[len(found.rstrip(".,;:!?)]}>'\"*_~")):]


IMAGE_EXT = "png|jpe?g|gif|svg|webp|avif|ico|pdf"
# Applied in order; the text is first folded to half-width so full-width digits and letters cannot slip past.
FOLD = {ord(wide): chr(ord(wide) - 0xFEE0) for wide in
        "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ．／＠"}
MASKS = (
    # no word boundary before the scheme: Chinese text, "_" or a letter glued to it ("见https://…") still counts
    (re.compile(r"(?i)(?:https?|wss?|ssh|ftp)://" + LINK_PATH + r"+"), hidden_link),
    # a period after the address ends the sentence ("bind to 10.0.0.5."); a further number (1.2.3.4.5) or a further
    # label (203.0.113.12.example.com, 1.2.3.4.md) does not: such a host is left to the host rules, which take it whole
    (re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?!\d|\.[A-Za-z0-9])"), "［地址已隐去］"),
    # IPv6 groups may be split by ASCII or full-width colons ("2001：db8：：1"); full-width colons are not
    # folded above, because ordinary Chinese text uses them and the page shows the text as written. An address
    # may follow a label and a colon ("IPv6:2001:…") and be followed by one ("…::1：见下"), so a colon only
    # counts as "more address" when another group comes after it.
    # The same shape is also a ratio, step list or time ("按 1：1：1：1：1 分配", "按 1:1:1:1:1 分配",
    # "预算 100：50：30：20：10", "时间 2026：12：10：08：30"), so a match is masked only when the standard library reads
    # it (full-width colons folded) as an address: all eight groups. Fewer groups followed by "::" ("2001:db8:0:0:0::1")
    # are left to the short-form rule below, which takes the address whole. A match may start inside a word
    # ("vfe80:0:0:0:0:0:0:1"), since only a valid address is masked.
    (re.compile(r"(?i)(?<!\.)(?:[0-9a-f]{1,4}[:：]){4,7}[0-9a-f]{1,4}(?![0-9a-f]|[:：][0-9a-f])"),
     short_ipv6),
    # the short form with "::" (2001:db8::1, fe80::1, dead::beef), decided by short_ipv6(). A name before "::"
    # that is glued to a letter (std::move, Foo::class) never starts a match; and the two colons are of one
    # kind, so that "（见上）：:27" — a full-width colon before a line number — is not read as "::27".
    (re.compile(r"(?i)(?<![0-9a-z.])(?:[0-9a-f]{1,4}(?:[:：][0-9a-f]{1,4}){0,6})?(?:::|：：)"
                r"(?:[0-9a-f]{1,4}(?:[:：][0-9a-f]{1,4}){0,6})?(?![0-9a-z]|[:：][0-9a-f])"),
     short_ipv6),
    # a MAC address (00:1A:2B:3C:4D:5E; six to eight pairs, which covers EUI-64) split by ASCII colons; the IPv6
    # rules above do not take it, since the standard library does not read it as an address. It may follow a label
    # and a colon ("MAC:00:1A:…", "eth0:00:1a:…", "网卡地址：00:1A:…"): two hex letters that end a word ("AC" of
    # "MAC:") are that label and stay. With full-width colons the same shape is a ratio of two-digit numbers
    # ("预算 10：20：30：40：50：60") and is kept.
    (re.compile(r"(?i)(?<![0-9a-f])(?P<label>[a-f]{2}:(?<=[g-z][a-f]{2}:))?[0-9a-f]{2}(?::[0-9a-f]{2}){5,7}(?![0-9a-f]|:[0-9a-f])"),
     lambda match: (match.group("label") or "") + "［地址已隐去］"),
    # an e-mail address, in ASCII classes only: Chinese text glued to it stays ("发至ops@example.com确认"), and a
    # match starts only where a run of address characters does, which keeps a long line linear. The last label is
    # letters (or punycode, xn--…) and no image or document extension, so react@18.3.1, buffers@0.1.1 and
    # logo@2x.png are no address, while ops@51x.example.cn is one.
    (re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?!\d+(?:\.\d+)?x\.(?:" + IMAGE_EXT + r")(?![A-Za-z0-9-]))"
                r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?!(?:" + IMAGE_EXT + r")(?![A-Za-z0-9-]))"
                r"(?:[A-Za-z]{2,}|xn--[A-Za-z0-9-]+)(?![A-Za-z0-9-]|\.[A-Za-z0-9])"), "［邮箱已隐去］"),
    # an e-mail address under a Chinese top-level domain (ops@例子.中国); only these listed endings are taken, so the
    # Chinese text after the address stays ("ops@例子.中国确认" keeps "确认")
    (re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?:[\w-]+\.)+(?:中国|中國|公司|网络|網絡|在线|集团|香港|台湾|台灣)"),
     "［邮箱已隐去］"),
    # a host name without a scheme, by top-level domain (SUFFIXES, RARE_SUFFIXES). Country codes and generic
    # suffixes are listed only when they are neither a file extension (md py sh rs pl so ps ml mm) nor an English
    # word or a common property name (id in it is to do no at be by my me us as am): a host under such a suffix
    # written without a scheme is not recognised here, while with a scheme (https://…) the first rule masks every
    # link. File names (.sh .ts .md .yaml …) are not hosts, and
    # neither is a dotted name that goes on after the domain (taobao.tbk.item.info.get, foo.dev.ts) — except a
    # country code after com/net/org (example.com.au). Both ends are checked against ASCII only, so a host glued to
    # Chinese text ("访问shop.example.co.uk见下") is still masked whole; an underscore ends a host only where it does
    # not join it to an identifier, so "_api.example.cn_" in italics is masked and "example.cn_backup" is not.
    (re.compile(HOST_LEAD + r"(?:" + HOST_LABEL + r")+(?:(?:com|net|org|co|edu|gov|ac)\.[a-z]{2}|" + SUFFIXES + r")" + HOST_TAIL),
     hidden_link),
    (re.compile(HOST_LEAD + r"(?:" + HOST_LABEL + r"){2,}(?:" + RARE_SUFFIXES + r")" + HOST_TAIL), hidden_link),
    # a machine on a private network (nas.local, build.lan, db.internal); "settings.local.json" is a file name
    (re.compile(HOST_LEAD + r"(?:" + HOST_LABEL + r")+(?:local|lan|internal|intranet|corp|localdomain|home\.arpa)" + HOST_TAIL),
     hidden_link),
    # a mainland mobile number, with or without the country code in front (+86, 86, 0086); the groups may be split
    # by a space or by an ASCII, full-width or typographic hyphen (free_cell() has collapsed white space already)
    (re.compile(r"(?<!\d)(?:(?:\+|00)?86[ \-－‐‑–—]?)?1[3-9]\d(?:[ \-－‐‑–—]?\d{4}){2}(?!\d)"), "［号码已隐去］"),
    # "sk-" must start a word ("risk-wdr-…" is a file name, not a key); the other prefixes are distinctive
    # enough to be masked even when glued to the word before them
    (re.compile(r"(?:(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                r"|AKIA[0-9A-Z]{16}|LTAI[0-9A-Za-z]{12,}|xox[baprs]-[A-Za-z0-9-]{10,}"
                r"|(?<![A-Za-z0-9])sk_(?:live|test)_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{30,}|glpat-[A-Za-z0-9_-]{20,}"
                r"|eyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]+)"), "［令牌已隐去］"),
)


# Deliberately conservative: a lone name shaped exactly like a host (item.info) is masked, since it cannot be told apart.
def mask(text: object) -> str:
    """Addresses, links, contact details and tokens never reach the page, whatever a notice or a title says."""
    text = ("" if text is None else str(text)).translate(FOLD)
    for pattern, label in MASKS:
        text = pattern.sub(label, text)
    return text


def free_cell(text: object, limit: int = 0) -> str:
    """A table cell for text somebody typed — a title, a notice, a reason: masked first, then made safe.

    Every such field goes through here, so that what mask() promises does not depend on which column
    a writer happened to put an address in. White space is collapsed before masking, as md_cell() would
    collapse it after: the masks see the text in the form in which it reaches the page ("138  1234\t5678").
    """
    return md_cell(mask(re.sub(r"\s+", " ", "" if text is None else str(text))), limit)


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
                ["gh", "pr", "list", "-R", slug, "--state", "open", "--limit", str(PR_LIMIT + 1),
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


def code_log(kb, code, ref: str) -> Optional[List[Tuple[str, int, str]]]:
    """(sha, commit time, title) of every first-parent commit on the code repository's main."""
    out = kb.git_text(code.path, "log", "--first-parent", "--format=%h%x09%ct%x09%s", ref, "--")
    if out is None:
        return None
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


def site_urls(sync_options: object = None) -> Dict[str, str]:
    """Repository path -> docs-site URL for every mirrored page; empty when the sync script cannot say.

    `sync_options` are the options the running sync uses (archive mode, change window); the defaults
    otherwise. With the wrong ones a record outside the site would be linked, and one inside called absent.
    """
    try:
        sync = load_script("sync_oink_docs", "sync-oink-docs.py")
        specs = sync.collect_doc_specs(sync_options or sync.SyncOptions())[0]
        urls = {}
        for spec in specs:
            try:
                with (sync.CONTENT_DIR / spec.target_rel).open(encoding="utf-8") as page:
                    header = page.read(4096).split("\n---\n", 1)[0].splitlines()
                digest = sync.source_digest((sync.REPO_ROOT / spec.source_rel).read_text(encoding="utf-8"))
                if (f"source_path: {sync.yaml_str(spec.source_rel)}" in header
                        and f"source_sha256: {sync.yaml_str(digest)}" in header):
                    urls[spec.source_rel] = sync.target_to_url(spec.target_rel)
            except (OSError, UnicodeError):
                continue
        return urls
    except Exception as error:          # the overview still appears, with plain names where links would be
        print(f"[lanes] WARN: 文档站地址没有读到，总览里的出处不带链接：{error}", file=sys.stderr)
        return {}


def doc_health(code_repo: Optional[str] = None, sync_options=None, overview=None) -> Dict[str, object]:
    """What scripts/check-devlog.py finds in the hand-written pages, and the status each dated record declares."""
    try:
        lint = load_script("check_devlog", "check-devlog.py")
        pages = lint.load_pages()
        facts = lint.gather_facts(code_repo=code_repo, sync_options=sync_options)
        facts.overview = overview
        found = lint.run(pages, facts)
    except Exception as error:
        return {"error": f"{type(error).__name__}: {error}", "findings": [], "dated": []}
    addresses = lint.site_addresses(pages)[0]        # url, slug and the slugs of the sections above a page count
    # Only Hugo's preview includes drafts (-D). Still show their titles,
    # paths and findings in production, without publishing a dead link.
    preview = bool(sync_options and sync_options.lanes)
    hidden = {page.rel for page in pages if not lint.published(page, facts, preview)}

    def url(rel):
        return None if rel in hidden else addresses.get(rel)

    return {
        "error": None,
        "findings": [{"level": item.level, "check": item.check, "path": item.path, "url": url(item.path),
                      "line": item.line, "message": item.message} for item in found],
        "dated": sorted(({"date": page.dated, "title": page.front.get("linktitle") or page.front.get("title") or page.name,
                          "url": url(page.rel), "status": page.front.get("doc_status") or "",
                          "draft": page.draft} for page in pages if page.dated),
                        key=lambda row: row["date"], reverse=True),
    }


def change_title(text: str, fallback: str) -> str:
    for line in text.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


BOARDS: Dict[Tuple[str, str], object] = {}


def source_board(code_repo: Optional[str] = None, runs_dir: Optional[str] = None):
    kb = load_script("kanban", "kanban.py")
    code_path = str(code_repo or os.environ.get("COULI_CODE_REPO") or kb.sibling("rebate-platform"))
    runs_path = str(runs_dir or os.environ.get("COULI_RUNS_DIR") or kb.sibling("couli-runs"))
    # One board per source pair for the life of the process: it rebuilds only when a source changed,
    # which keeps the once-a-minute refresh under --serve cheap.
    return BOARDS.get((code_path, runs_path)) or BOARDS.setdefault((code_path, runs_path), kb.Board(code_path, runs_path, False))


def prefetch_sources(code_repo=None, runs_dir=None):
    """Do the network work before acquiring the shared sync/build lock."""
    board = source_board(code_repo, runs_dir)
    board.fetch()
    for repo in (board.plan, board.code):
        open_prs(repo.web_url(), True)
    return board


def collect(code_repo: Optional[str] = None, runs_dir: Optional[str] = None, orch_dir: Optional[str] = None,
            fetch: bool = True, now: Optional[datetime] = None, sync_options: object = None,
            prefetched_board=None) -> Dict[str, object]:
    """Everything the page shows, as plain data."""
    kb = load_script("kanban", "kanban.py")
    board = prefetched_board if prefetched_board is not None else source_board(code_repo, runs_dir)
    code_path = str(board.code.path)
    if fetch and prefetched_board is None:
        board.fetch()
    data = board.get()
    now = now or datetime.now(TZ)
    plan_remote = board.plan.ref()
    base = baseline(kb, kb.ROOT, plan_remote)

    # ---- ledger entries, by the line of the 05 task they were split from
    inflight = getattr(board, "inflight", {})
    subs = []
    for task in data["tasks"]:
        for entry in task["ledger"]:
            subs.append({**entry, "line": task["line"], "parent": task["id"]})
    # A dependency may be an entry no 05 task claims (an orphan); the whole ledger decides, not only the joined part.
    orphans = data["ledger"].get("orphans", [])
    effective = {row["id"]: row["status"] for row in data["ledger"]["entries"]}
    effective.update((row["id"], row["state"]) for row in [*subs, *orphans])
    done_ids = {key for key, state in effective.items() if state == "done"}
    void_ids = {key for key, state in effective.items() if state == "void"}
    known_ids = effective.keys()

    ledger_source = data["sources"]["ledger"]
    ref = ledger_source.get("commit")
    if not ref and board.code.available:
        found = board.code.ref()
        ref = found[1] if found and found[0] != "HEAD" else None
    history = code_log(kb, board.code, ref) if ref and not ledger_source.get("local_only") else None
    log = history or []
    runs_known = data["sources"]["runs"]["available"]
    history_known = history is not None and ledger_source.get("history_available", True)
    last_merge: Dict[str, int] = {}
    for _, when, title in log:
        task = kb.commit_task(title)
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
            "todo": states.get("todo", 0) + states.get("recorded", 0), "planned": states.get("planned", 0) + states.get("unknown", 0),
            "landed": states.get("landed", 0),
            "documented": states.get("documented", 0) + states.get("standing", 0),
            "parked": states.get("deferred", 0) + states.get("void", 0),
            "subs_done": sum(entry["state"] == "done" for entry in mine), "subs_total": len(mine),
            "subs_running": sum(entry["state"] == "in_progress" for entry in mine),
            "subs_todo": sum(entry["state"] == "todo" for entry in mine),
            "last_merge": last_merge.get(line["id"]),
        })

    running = []
    for entry in [*subs, *orphans]:
        if entry["state"] != "in_progress":
            continue
        claim = inflight.get(entry["id"], {})
        acquired = iso_stamp(claim["acquired_at"]) if claim.get("acquired_at") else "—"
        heartbeat = iso_stamp(claim["heartbeat_at"]) if claim.get("heartbeat_at") else "—"
        running.append({"id": entry["id"], "line": entry.get("line", "未归组"), "title": entry["title"], "step": entry.get("step") or "—",
                        "session": tidy_session(claim.get("session")) or None, "expired": bool(claim.get("expired")),
                        "active": bool(claim.get("active")),
                        "acquired": acquired, "heartbeat": heartbeat})
    todo = []
    for entry in subs:
        if entry["state"] != "todo":
            continue
        deps = [{"id": dep, "done": dep in done_ids, "void": dep in void_ids, "known": dep in known_ids} for dep in entry["deps"]]
        hold = ("父任务已作废，待核实" if entry.get("parent_void") else
                "依赖格式有误，待核实" if not entry.get("deps_valid", True) else
                "认领情况未知，待核实" if not runs_known else
                "合并情况未知，待核实" if not history_known else "")
        todo.append({"id": entry["id"], "line": entry["line"], "title": entry["title"], "type": entry.get("type") or "—",
                     "deps": deps, "hold": hold, "ready": not hold and all(dep["done"] for dep in deps),
                     # a dependency that was cancelled, or that the ledger does not have, will never be merged
                     "stuck": any(not dep["done"] and (dep["void"] or not dep["known"]) for dep in deps)})

    cutoff = int((now - timedelta(days=RECENT_DAYS)).timestamp())
    recent_all = [row for row in log if row[1] >= cutoff]
    recent = []
    for sha, when, title in recent_all:
        if kb.LEDGER_UPKEEP.match(title):
            continue
        number = kb.PR_SUFFIX.search(title)
        recent.append({"sha": sha, "when": when, "task": kb.commit_task(title),
                       "title": kb.PR_SUFFIX.sub("", title).strip(), "pr": int(number.group(1)) if number else None})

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

    owner_items = []
    # A title and a default read from main may no longer appear in the working copy.
    # Compare all owner sources in one Git call, and pin fallbacks to the actual commit.
    owner_sources = {str((i.get("src") or {}).get("file")) for i in data["open_items"]
                     if i["kind"] == "decision" and (i.get("src") or {}).get("file")}
    main = plan_remote[1] if base.get("remote") else None
    delta = kb.git(kb.ROOT, "diff", "--name-only", "-z", main, "--", *sorted(owner_sources)) if main and owner_sources else None
    changed_sources = set(delta.decode("utf-8", "replace").split("\0")) if delta is not None else owner_sources
    for item in data["open_items"]:
        if (item["kind"] == "decision" and item["status"] in ACTIVE and not item.get("same_as")
                and str(item.get("owner") or "").startswith("负责人")):
            source = str((item.get("src") or {}).get("file") or "")
            remote_url = f"{web}/blob/{main}/{urllib.parse.quote(source)}" if web and main and source else None
            line = (item.get("src") or {}).get("line")
            if remote_url and isinstance(line, int):
                remote_url += f"#L{line}"
            terms = [text for name, text in item.get("fields", [])
                     if "默认" in name or "现在怎么处理" in name or "阻塞任务" in name]
            owner_items.append({"id": item["id"], "title": item["title"], "group": item["group"],
                                "terms": "。".join(terms),
                                "due": item.get("due_short") or item.get("due") or "", "overdue": bool(item.get("overdue")),
                                "site": urls.get(source) if source not in changed_sources else None,
                                "github": remote_url, "different_source": source in changed_sources})

    sources = data["sources"]
    metrics = data["ledger"]["metrics"]
    orch = Path(orch_dir or os.environ.get("COULI_ORCH_DIR") or Path.home() / "couli-orch")
    freeze = freeze_state(orch)
    notices = read_notices(board.runs)
    owner = read_owner()
    last_notice: Dict[str, Dict[str, str]] = {}
    for notice in notices:
        last_notice[notice["sender"].lower()] = notice
    orch_rows = orch_lanes(orch, freeze["lanes"], bool(freeze["on"]), now)
    for lane in orch_rows:
        latest = last_notice.get(lane["name"].lower()) or {}
        lane["last_notice"] = latest.get("when")
        lane["last_notice_at"] = latest.get("at")
    code_web = sources["ledger"].get("web_url")
    query_prs = fetch and prefetched_board is None
    overview = {
        "generated_at": now, "planning": sources["planning"], "ledger": sources["ledger"],
        "runs_available": sources["runs"]["available"], "spec_ref": sources.get("spec_ref") or {},
        # A successful fetch of the same SHA need not invalidate parsed planning data.
        "fetched_at": board.plan.fetch_at.strftime("%H:%M:%S") if board.plan.fetch_at else None,
        "owner": owner,
        "owner_steps": step_progress(kb, owner, {entry["id"]: entry for entry in [*subs, *orphans]}, board.runs,
                                     bool(sources["ledger"].get("available")) and runs_known, now),
        "clients_missing": [row["name"] for row in sources.get("clients", []) if not row["available"]],
        # kanban's Repo.fetch() leaves its note when a fetch failed and keeps it until one succeeds, so a refresh
        # under --serve that does not fetch still says that the last fetch failed, as the data-source warning does
        "fetch_failed": bool(board.plan.fetch_error), "fetch_tried": fetch,
        "baseline": base, "freeze": freeze, "orch_lanes": orch_rows, "notices": notices[-NOTICE_ROWS:][::-1],
        "code_prs": open_prs(code_web, query_prs, now), "plan_prs": open_prs(web, query_prs, now),
        "lines": lines, "running": running, "todo": todo, "orphans": orphans,
        "history_available": history is not None,
        "recent": recent, "recent_chores": len(recent_all) - len(recent),
        "decisions": decisions, "decision_urls": urls, "owner_items": owner_items,
        "operations": metrics.get("operations"), "acceptance": metrics.get("acceptance"),
        "warnings": list(data["warnings"]), "code_web": sources["ledger"].get("web_url"), "plan_web": web,
    }
    # The health section is always present. Inspect this run's headings, not a previous lanes.md.
    overview["docs"] = doc_health(code_path, sync_options, lambda: render(overview))
    return overview


# ---------------------------------------------------------------- page

FRONT_MATTER = """---
title: 开发线总览（自动生成）
linkTitle: 开发线总览
description: 等负责人拍板的事项、各开发线的状态与任务进度、在途与待开工任务、近期合并、最新决定，以及本站镜像是否落后远端主干；由脚本从工程台账、在途状态与远端主干生成。
weight: 5
generated_by: scripts/sync-dev-lanes.py
synthetic_section: true
search_keywords: [开发线, 在途, 台账, 进度, 冻结, 放行, 基线, lanes]
---
"""

FREEZE_SOURCE = "docs/changes/20261202-首单闭环聚焦与冻结.md"


def link(label: str, site: Optional[str], github: Optional[str]) -> str:
    target = site or github
    if not target:
        return label
    return "[" + label.replace("[", "\\[").replace("]", "\\]") + f"]({target})"      # a bracket in a title must not end the label


def task_cell(ident: object, line: object) -> str:
    """`B1-13o`; the line is written after it only when the id does not start with it."""
    ident, line = md_cell(ident), md_cell(line)
    return f"`{ident}`" if not line or ident.startswith(f"{line}-") else f"`{ident}`（{line} 线）"


def details(title: str, body: List[str]) -> List[str]:
    """A block that starts folded: rows the reader opens only when they matter."""
    return [f"> [!DETAILS] {title}", ">", *[("> " + line) if line else ">" for line in body], ""]


def fetch_note(data: Dict[str, object]) -> str:
    """What the header says about the remote: fetched (and when), tried and failed (now or on an earlier refresh
    of --serve), or not tried (--no-fetch)."""
    if data.get("fetch_failed"):
        earlier = f"（本进程上次拉取于 {data['fetched_at']}）" if data.get("fetched_at") else ""
        when = "本次" if data.get("fetch_tried", True) else "最近一次"
        return f"，{when}拉取远端失败，用的是本机已有的提交" + earlier
    if data.get("fetched_at"):
        if not data.get("fetch_tried", True):
            return f"，本次没有拉取远端（本进程上次拉取于 {data['fetched_at']}）"
        return f"，远端主干拉取于 {data['fetched_at']}"
    return "，本次没有拉取远端"


def render(data: Dict[str, object]) -> str:
    """The page. What needs somebody's attention comes first; reference material (baseline, notes) comes last."""
    base = data["baseline"]
    remote = base.get("remote")
    urls = data.get("decision_urls") or {}
    now: Dict[str, str] = {}        # one line per section for the summary at the top, keyed by section

    head: List[str] = [
        FRONT_MATTER,
        "> [!NOTE] 本页由 `scripts/sync-dev-lanes.py` 生成，不要手改",
        STAMP_PREFIX + data["generated_at"].strftime("%Y-%m-%d %H:%M") + fetch_note(data) + "。",
        "",
    ]

    behind = base.get("behind")
    if remote is None:
        head += ["> [!WARNING] 无法判断本站镜像是否落后",
                 "> 本机没有规划仓库远端 `main` 的提交。`/plan/`、`/decisions/`、`/design/` 读的是本机工作树，可能落后或含未合并内容。", ""]
    elif behind:
        head += [f"> [!WARNING] 本站镜像落后远端主干 {behind} 个提交",
                 "> `/plan/`、`/decisions/`、`/design/` 读的是本机工作树，下面这些已合并的提交还不在本机，"
                 "站内对应页面是旧文字："]
        commits = base["missing_commits"]
        head += [f"> - `{sha}` {free_cell(title, 110)}" for sha, title in commits[:MISSING_ROWS]]
        if len(commits) > MISSING_ROWS:
            head.append(f"> - 另有 {len(commits) - MISSING_ROWS} 个提交未列出")
        if base["missing_changes"]:
            head.append("> ")
            head.append("> 站内缺的已合并变更记录：" + "、".join(f"`{Path(name).name}`" for name in base["missing_changes"]) + "。")
        head += ["> ", f"> 处理：在规划仓库把远端主干合进本机分支（`{PULL_ADVICE}`），文档站会自动重新同步。", ""]

    for text in data["warnings"]:
        head += ["> [!CAUTION] 数据源告警", "> " + free_cell(text), ""]

    # ---- owner decisions
    items = data.get("owner_items") or []
    owner_part = ["## 等负责人拍板或确认 {#owner-open}", ""]
    if items:
        overdue = sum(bool(item.get("overdue")) for item in items)
        has_due = lambda item: bool(str(item.get("due") or "").strip("— "))
        # past their date first, then those with a date; the sort is stable, so each group keeps the order of its source
        ordered = sorted(items, key=lambda item: (not item.get("overdue"), not has_due(item)))
        rows = []
        for item in ordered[:OWNER_ROWS]:
            due = free_cell(item.get("due")) if has_due(item) else "—"
            title = free_cell(item["title"], 110)
            if item.get("terms"):
                title += " · " + free_cell(item["terms"], 240)
            rows.append([md_cell(item["id"]), title,
                         f"**{due}（已过）**" if item.get("overdue") else due,
                         link(free_cell(item["group"]), item.get("site"), item.get("github"))
                         + ("（本机版本未核实）" if item.get("different_source") and not item.get("github") else "")])
        owner_part += [f"规划文档里还有 {len(items)} 项写着等负责人拍板或确认"
                       + (f"，其中 {overdue} 项已过登记的期限" if overdue else "")
                       + "。默认处理和依赖限制以每一项的原文为准；也可以用看板逐项看：`python3 scripts/kanban.py`。", "",
                       *table(["编号", "事项与现行处理", "期限", "出处"], rows), ""]
        if len(items) > OWNER_ROWS:
            owner_part += [f"另有 {len(items) - OWNER_ROWS} 项没有列出。", ""]
        now["owner"] = (f"**等负责人拍板或确认 {len(items)} 项**" + (f"，其中 {overdue} 项已过登记的期限" if overdue else "")
                        + "。派工前请[逐项核对依赖限制](#owner-open)。")
    else:
        owner_part += ["规划文档里没有等负责人拍板的事项。", ""]
        now["owner"] = "规划文档里没有等负责人拍板的事项。"

    # ---- baseline
    planning, ledger, spec = data["planning"], data["ledger"], data["spec_ref"]
    rows = []
    if remote:
        rows.append(["规划仓库远端主干", f"`{remote['sha']}`，提交于 {stamp(remote['committed_at'])}"])
    drift = "与远端主干一致" if behind == 0 and base.get("ahead") == 0 else (
        f"落后 {behind} 个提交，领先 {base.get('ahead')} 个提交" if behind is not None else "无法比较")
    rows.append(["本机规划工作树（本站镜像的来源）",
                 f"`{base.get('head') or '—'}`（{free_cell(base.get('branch') or '—')}），{drift}"
                 + (f"，另有 {base['dirty']} 个文件未提交" if base.get("dirty") else "")])
    if ledger.get("available"):
        rows.append(["代码仓库远端主干", f"`{ledger.get('sha')}`，提交于 {ledger.get('committed_at')}"
                     + (f"（{free_cell(ledger['note'])}）" if ledger.get("note") else "")])
        if spec.get("sha"):
            ahead, lag = spec.get("ahead"), spec.get("behind")
            relation = ("与规划主干的差异未知" if ahead is None or lag is None or not remote
                        else f"与规划主干分叉，领先 {ahead} 个提交，落后 {lag} 个提交" if ahead and lag
                        else f"领先规划主干 {ahead} 个提交" if ahead
                        else f"落后规划主干 {lag} 个提交" if lag else "与规划主干一致")
            rows.append(["代码仓库对齐到的规划版本（`SPEC_REF`）", f"`{spec['sha']}`，{relation}"])
    elif ledger.get("local_only"):
        rows.append(["代码仓库本地检出", f"`{ledger['sha']}`，本地台账 {ledger['local_count']} 条，无法核实主干合并进度"])
    else:
        rows.append(["代码仓库", "没有读到工程台账，开发状态未知"])
    rows.append(["在途状态", "已读取运行目录的认领与状态文件" if data["runs_available"] else "没有读到运行目录，在途情况未知"])
    operations, acceptance = data.get("operations"), data.get("acceptance")
    if operations:
        rows.append(["接口实现", f"{operations['total'] - operations['planned']} / {operations['total']} 个已实现（其余仍标 `planned`）"])
    if acceptance is not None:
        rows.append(["验收记录", f"共 {acceptance.get('rows', 0)} 条，结果为 pass 或 waived 且记录齐全 {acceptance.get('passed', 0)} 条"
                     f"，同类结果待补证据 {acceptance.get('incomplete', 0)} 条"
                     if acceptance.get("exists") else "代码仓库主干上还没有验收记录文件（0 条）"])
    baseline_part = ["## 基线 {#baseline}", "", *table(["项目", "现状"], rows, "fields"), ""]
    now["baseline"] = ("**本站镜像**：" + ("本机没有规划仓库远端主干的提交，无法判断是否落后" if remote is None
                                        else f"本机规划工作树{drift}" + (f"，另有 {base['dirty']} 个文件未提交" if base.get("dirty") else ""))
                       + "。[基线](#baseline)")

    # ---- freeze
    freeze = data["freeze"]
    freeze_part = ["## 冻结与放行 {#freeze}", ""]
    if not freeze["known"]:
        freeze_part += ["本机没有编排目录，读不到冻结开关。", ""]
        now["freeze"] = "**冻结开关**：本机没有编排目录，读不到。"
    elif freeze["on"]:
        lanes = "、".join(f"`{free_cell(name)}`" for name in freeze["lanes"]) or "（名单为空）"
        freeze_part += [f"冻结开关**开着**，编排只拉起放行名单里的线：{lanes}。", ""]
        if freeze["reason"]:
            freeze_part += ["> " + free_cell(freeze["reason"]), ""]
        freeze_part += ["放行范围与刹车规则见 " + link("首单闭环聚焦与冻结", urls.get(FREEZE_SOURCE), github_blob(data.get("plan_web"), FREEZE_SOURCE))
                        + "；解冻只由负责人决定。", ""]
        now["freeze"] = f"**冻结开关开着**，只放行 {len(freeze['lanes'])} 条线：{lanes}。[冻结与放行](#freeze)"
    else:
        freeze_part += ["冻结开关**没有打开**，编排按常规拉起各线。", ""]
        now["freeze"] = "**冻结开关没有打开**，编排按常规拉起各线。"

    # ---- orchestration lanes: the ones the freeze lets run are shown, the ones it holds back are folded
    orch_part = ["## 编排线现状 {#orch-lanes}", ""]
    if data["orch_lanes"]:
        shown, parked = [], []
        elsewhere = 0       # lanes whose registered session is gone but which announced something lately
        for lane in data["orch_lanes"]:
            alive = {True: "**在跑**", False: "没在跑", None: "查不到"}[lane["alive"]]
            rank = 0 if lane["alive"] is True else 2
            if lane["alive"] is False and announced_lately(lane, data["generated_at"]):
                alive, elsewhere, rank = "登记的会话没在跑，近 2 小时有公告", elsewhere + 1, 1
            hold = ("长期停放" if lane["held_until"] and lane["held_until"] - data["generated_at"].timestamp() > 365 * 86400
                    else f"暂停到 {stamp(lane['held_until'])}" if lane["held_until"] else "到点可拉起")
            name, seen, notice = f"`{free_cell(lane['name'])}`", stamp(lane["seen"]), free_cell(lane["last_notice"] or "—")
            if lane["allowed"]:
                shown.append((rank, [name, alive, seen, hold, notice]))
            else:
                parked.append([name, alive, seen, notice])
        running_now = sum(lane["alive"] is True for lane in data["orch_lanes"])
        active = (f"编排登记了 {len(data['orch_lanes'])} 条线，其中 {running_now} 条登记的会话在跑。"
                  + (f"另有 {elsewhere} 条线近 2 小时内发过公告：它们由别的会话在推进，「会话进程」一列只认拉起脚本登记的那个会话。"
                     if elsewhere else ""))
        orch_part += [active + "「上次在跑」是自动拉起守护最后一次看到该会话进程的时间；「最近公告」只统计公告日志末尾一段。", ""]
        if shown:
            if parked:
                orch_part += [f"冻结期放行的 {len(shown)} 条线，在跑的和刚发过公告的排在前面：", ""]
            # the sort is stable: within one rank the lanes keep the order of the registry
            orch_part += [*table(["线", "会话进程", "上次在跑", "自动拉起", "最近公告"],
                                 [row for _, row in sorted(shown, key=lambda pair: pair[0])]), ""]
        if parked:
            orch_part += details(f"冻结期内停着的 {len(parked)} 条线", table(["线", "会话进程", "上次在跑", "最近公告"], parked))
        now["orch"] = (f"编排登记了 {len(data['orch_lanes'])} 条线：{running_now} 条登记的会话在跑"
                       + (f"，另有 {elsewhere} 条近 2 小时内发过公告（由别的会话在推进）" if elsewhere else "") + "。[编排线现状](#orch-lanes)")
    else:
        orch_part += ["本机没有读到编排的开发线清单。", ""]

    # ---- running
    running_part = ["## 在途任务 {#inflight}", ""]
    if not ledger.get("available") or not data["runs_available"]:
        now["running"] = "工程台账或运行目录未读到，在途情况未知。"
        running_part += [now["running"], ""]
    elif data["running"]:
        rows = []
        for item in data["running"]:
            times = [text for text in (item["acquired"], item["heartbeat"]) if text and text != "—"]
            # claimed at / last heartbeat; one time when they are the same minute
            beat = (" / ".join(dict.fromkeys(times)) or "—") + ("（已过期，仍有运行记录）" if item["expired"] and item.get("active") else "（已过期）" if item["expired"] else "")
            rows.append([task_cell(item["id"], item["line"]), free_cell(item["title"], 70), free_cell(item["step"]),
                         free_cell(item["session"] or "—"), beat])
        running_part += [*table(["任务", "标题", "步骤", "会话", "认领于 / 最近心跳"], rows), ""]
        expired = sum(bool(item["expired"]) for item in data["running"])
        active = sum(bool(item["expired"] and item.get("active")) for item in data["running"])
        if expired:
            running_part += ["认领过期只表示会话超过 20 分钟没有续期。标了「仍有运行记录」的，任务目录近 90 分钟还在写文件，"
                             "多半有脚本在跑，接手前先核实；其余的近 90 分钟没有运行记录，其他会话可以接手。", ""]
            parts = [f"{active} 个认领过期但仍有运行记录"] if active else []
            parts += [f"{expired - active} 个认领已过期且近 90 分钟没有运行记录"] if expired > active else []
        now["running"] = (f"**在途任务 {len(data['running'])} 个**" + ("，其中 " + "，".join(parts) if expired else "")
                          + "。[在途任务](#inflight)")
    else:
        running_part += ["现在没有会话认领任务。", ""]
        now["running"] = "现在没有会话认领任务。"

    # ---- open pull requests
    prs_part = ["## 在途 PR {#open-prs}", ""]
    counts = []
    for label, web, answer in (("代码仓库", data.get("code_web"), data.get("code_prs")),
                               ("规划仓库", data.get("plan_web"), data.get("plan_prs"))):
        prs, asked = answer if isinstance(answer, tuple) else (answer, None)
        when = f"（查询于 {asked.strftime('%H:%M')}）" if asked else ""
        truncated = prs is not None and len(prs) > PR_LIMIT
        count = f"至少 {PR_LIMIT + 1}" if truncated else str(len(prs or []))
        counts.append(f"{label}没有查到" if prs is None else f"{label} {count} 个")
        if prs is None:
            prs_part += [f"{label}：没有查到最新的列表（需要本机已登录 `gh` 且联网；超过 {PR_MAX_AGE // 60} 分钟没有新结果就不再显示旧的）。", ""]
        elif not prs:
            prs_part += [f"{label}：没有打开的 PR{when}。", ""]
        else:
            rows = [[f"[#{pr['number']}]({web}/pull/{pr['number']})", free_cell(pr["title"], 90), iso_stamp(pr["created"]),
                     "、".join(f"`{free_cell(name)}`" for name in pr["labels"]) or "—", "草稿" if pr["draft"] else "—"]
                    for pr in sorted(prs[:PR_LIMIT], key=lambda pr: pr["number"] or 0)]
            limit = f"，只列 {PR_LIMIT} 个" if truncated else ""
            prs_part += [f"{label}有 {count} 个打开的 PR{when}{limit}：", "", *table(["PR", "标题", "创建于", "标签", "草稿"], rows), ""]
    now["prs"] = "**在途 PR**：" + "，".join(counts) + "。[在途 PR](#open-prs)"

    # ---- notices
    notices_part = ["## 最近公告 {#notices}", ""]
    if data["notices"]:
        rows = [[item["when"], free_cell(item["route"] or item["sender"] or "—", 40), free_cell(item["headline"], 130)]
                for item in data["notices"]]
        notices_part += ["各线与编排之间的公告日志，最新在前；只列标题的前一段，网址、地址与联系方式已隐去，全文在运行目录的公告日志里。", "",
                         *table(["时间", "发出方 → 接收方", "标题"], rows), ""]
    else:
        notices_part += ["没有读到公告日志。", ""]

    # ---- lines: one table per source, so that neither needs more columns than the page is wide
    plan_rows, ledger_rows = [], []
    for line in data["lines"]:
        plan_rows.append([f"**{line['id']}** {free_cell(line['name'])}", str(line["total"]), str(line["merged"]), str(line.get("landed", 0)), str(line["in_progress"]),
                          str(line["todo"]), str(line["planned"]), str(line["parked"]), str(line.get("documented", 0))])
        ledger_rows.append([f"**{line['id']}**", f"{line['subs_done']} / {line['subs_total']}" if line["subs_total"] else "—",
                            str(line["subs_running"]) if data["runs_available"] else "未知",
                            str(line["subs_todo"]), stamp(line["last_merge"]) if data.get("history_available", True) else "未知"])
    lines_part = [
        "## 各线进度 {#lines}", "",
        "规划任务取自 `规划/05` 任务表；台账拆分取自代码仓库 `ops/tasks/`。台账不记录一个任务是否已拆完，"
        "所以「已合并」只表示已拆出的子任务都合并了。"
        "客户端（APP、HM）不走台账，看三个客户端仓库主干的提交标题：「客户端已有代码」表示该有的端都有带这个编号的代码提交，"
        "只有部分端有的算进行中；都不代表做完，做完要看验收记录。", "",
        "规划任务（`规划/05` 任务表）：", "",
        *table(["线", "规划任务", "已合并", "客户端已有代码", "进行中", "台账待办", "未拆入台账", "远期 / 作废", "规划结案 / 常设"], plan_rows, "wide compact"), "",
        "台账子任务（代码仓库 `ops/tasks/`）：", "",
        *table(["线", "已合并 / 总数", "在途", "台账待办", "最近一次合并"], ledger_rows, "wide compact"), "",
    ]
    if data.get("clients_missing"):
        lines_part += [f"没有读到 {'、'.join(data['clients_missing'])} 端的仓库，这几端的进展未知，暂计在「未拆入台账」里。", ""]
    if data["lines"]:
        total = lambda key: sum(line[key] for line in data["lines"])
        landed = sum(line.get("landed", 0) for line in data["lines"])
        landed = f"客户端已有代码 {landed} 个、" if landed else ""
        now["lines"] = (f"**进度**：规划任务 {total('total')} 个，已合并 {total('merged')} 个、{landed}进行中 {total('in_progress')} 个；"
                        f"台账子任务已合并 {total('subs_done')} / {total('subs_total')}。[各线进度](#lines)")

    if not ledger.get("available"):
        now["lines"] = "未核实代码仓库主干台账，开发状态未知。[基线](#baseline)"
        lines_part = ["## 各线进度 {#lines}", "", now["lines"], ""]

    if data.get("orphans"):
        unmatched = [[free_cell(row["id"]), free_cell(row["title"], 70), free_cell(row["state_label"])]
                     for row in data["orphans"]]
        lines_part += ["未归组的台账任务不计入各线进度，核对 05 的父项后再派工。", "",
                       *table(["未归组任务", "标题", "有效状态"], unmatched), ""]

    # ---- todo: what somebody can act on is shown, what waits for another task is folded
    verified = data["runs_available"] and data.get("history_available", True) and ledger.get("history_available", True)
    todo_part = ["## 台账里待开工的任务 {#todo}" if verified else "## 台账待办，实际状态待核实 {#todo}", ""]
    if not ledger.get("available"):
        now["todo"] = "工程台账未读到，待办情况未知。"
        todo_part += [now["todo"], ""]
    elif data["todo"]:
        act, wait = [], []
        for item in data["todo"]:
            deps = "、".join(
                f"`{dep['id']}`" if dep["done"] else f"**`{dep['id']}`**"
                + ("（已作废）" if dep.get("void") else "" if dep.get("known", True) else "（台账里没有）")
                for dep in item["deps"]) or "—"
            row = [task_cell(item["id"], item["line"]), free_cell(item["type"]), free_cell(item["title"], 70), deps]
            if item.get("hold"):
                act.append(row + [item["hold"]])
            elif item["ready"] or item.get("stuck"):
                act.append(row + ["可开工" if item["ready"] else "**卡住，要改依赖**"])
            else:
                wait.append(row)                            # the folded block's title says what they all wait for
        act.sort(key=lambda row: row[-1] == "可开工")       # stuck ones first; stable within each kind
        ready = sum(item["ready"] for item in data["todo"])
        stuck = sum(bool(item.get("stuck")) for item in data["todo"])
        header = ["任务", "类型", "标题", "依赖"]
        availability = f"其中 {ready} 个依赖已齐" if verified else "认领或合并情况待核实"
        todo_part += [f"共 {len(data['todo'])} 个，{availability}" + (f"，{stuck} 个卡在不会再合并的依赖上" if stuck else "")
                      + "。加粗的依赖还没有合并；标了「已作废」或「台账里没有」的不会再合并，要改依赖。"
                      "冻结期内是否开工看放行范围，不看这张表。"
                      + ("下面先列现在能处理的（依赖已齐，或卡住要改依赖），还在等依赖的收在折叠块里。" if act and wait else ""), ""]
        if act:
            todo_part += [*table(header + ["依赖情况"], act), ""]
        if wait:
            todo_part += details(f"还在等依赖的 {len(wait)} 个任务", table(header, wait))
        now["todo"] = (f"**台账里待开工 {len(data['todo'])} 个**，其中 {ready} 个依赖已齐"
                       + (f"，{stuck} 个卡住要改依赖" if stuck else "") + "。[待开工的任务](#todo)")
        if not verified:
            now["todo"] = f"台账待办 {len(data['todo'])} 个，认领或合并情况待核实。[查看台账](#todo)"
    elif not verified:
        now["todo"] = "未核实认领或合并记录，实际待开工数量未知。"
        todo_part += [now["todo"], ""]
    else:
        todo_part += ["台账里没有待开工的任务。", ""]
        now["todo"] = "台账里没有待开工的任务。"

    # ---- recent merges
    recent_part = [f"## 近 {RECENT_DAYS} 天合并到代码仓库主干 {{#merged}}", ""]
    if data["recent"]:
        rows = []
        for item in data["recent"][:RECENT_ROWS]:
            pr = (f"[#{item['pr']}]({data['code_web']}/pull/{item['pr']})" if item["pr"] and data.get("code_web")
                  else f"#{item['pr']}" if item["pr"] else "—")
            rows.append([stamp(item["when"]), f"`{item['task']}`" if item["task"] else "—", free_cell(item["title"], 90), pr])
        recent_part += [*table(["合并时间", "任务", "标题", "PR"], rows), ""]
        rest = len(data["recent"]) - RECENT_ROWS
        tail = []
        if rest > 0:
            tail.append(f"另有 {rest} 个提交未列出")
        if data["recent_chores"]:
            tail.append(f"同期还有 {data['recent_chores']} 个台账维护提交（`chore(ops)`）没有列在表里")
        if tail:
            recent_part += ["；".join(tail) + "。", ""]
        now["recent"] = f"近 {RECENT_DAYS} 天有 {len(data['recent'])} 个功能提交合并到代码仓库主干。[近期合并](#merged)"
    else:
        recent_part += [f"近 {RECENT_DAYS} 天没有功能提交合并到主干"
                        + (f"（只有 {data['recent_chores']} 个台账维护提交）" if data["recent_chores"] else "") + "。", ""]
        now["recent"] = f"近 {RECENT_DAYS} 天没有功能提交合并到代码仓库主干。"

    if ledger.get("local_only") or not data.get("history_available", True):
        now["recent"] = "代码仓库主干近期合并情况未知。"
        recent_part = [recent_part[0], "", now["recent"], ""]

    # ---- decisions
    decisions_part = ["## 最新决定 {#decisions}", "",
                      "取自规划仓库远端主干的 `docs/changes/`，按日期倒序。这里只列标题，正文与取值以变更记录和 `规划/08` 为准。", ""]
    if data["decisions"]:
        rows = []
        for item in data["decisions"]:
            same = item.get("same", True)
            # a local copy that differs from the merged record is not linked: the title on this row is remote main's
            rows.append([item["date"], link(free_cell(item["title"], 80), item["site"] if same else None, item["github"]),
                         "**本机缺这份文件，本站没有**" if not item["local"]
                         else "**站内是本机版本，与远端主干不同**" if not same and item["site"]
                         else "**本机文件与远端主干不同**（没有可核实的站内副本）" if not same
                         else "已同步" if item["site"] else "本机有文件，尚无可核实的站内副本"])
        decisions_part += [*table(["日期", "变更记录", "本站镜像"], rows), ""]
        latest = data["decisions"][0]
        now["decisions"] = f"最新一份已合并的变更记录：{latest['date']}「{free_cell(latest['title'], 60)}」。[最新决定](#decisions)"
    else:
        decisions_part += ["没有读到远端主干上的变更记录。", ""]

    # ---- health of the hand-written pages
    docs = data.get("docs") or {"error": "没有运行", "findings": [], "dated": []}
    docs_part = ["## 开发文档体检 {#doc-health}", ""]
    if docs["error"]:
        docs_part += [f"这次没能检查手写页面（{free_cell(docs['error'], 120)}）。", ""]
        now["docs"] = "**文档体检**：这次没能检查手写页面。[开发文档体检](#doc-health)"
    else:
        errors = sum(item["level"] == "ERROR" for item in docs["findings"])
        notes = len(docs["findings"]) - errors
        docs_part += ["`scripts/check-devlog.py` 检查手写页面里脚本能判定的问题：写成未合并但已合并的 PR、不在远端主干上的基线提交、"
                      "缺少的强制区、失效的站内链接、放了太久的草稿、公开库不该出现的路径与地址。", ""]
        if docs["findings"]:
            rows = [["**错误**" if item["level"] == "ERROR" else "提醒", link(md_cell(item["path"]), item["url"], None), str(item["line"]),
                     free_cell(item["message"], 120)] for item in docs["findings"][:DOC_ROWS]]
            docs_part += [f"现在有 {errors} 个错误、{notes} 个提醒：", "", *table(["级别", "页面", "行", "问题"], rows), ""]
            if len(docs["findings"]) > DOC_ROWS:
                docs_part += [f"另有 {len(docs['findings']) - DOC_ROWS} 条没有列出，运行 `python3 scripts/check-devlog.py` 看全部。", ""]
        else:
            docs_part += ["现在没有查出问题。", ""]
        if docs["dated"]:
            rows = [[row["date"], link(free_cell(row["title"], 60), row["url"], None), free_cell(row["status"]) or "**没有写**",
                     "草稿" if row["draft"] else "—"] for row in docs["dated"]]
            docs_part += ["带日期的记录各自声明的状态（现行的要保持与现状一致；快照不改正文，后来的变化写在文首的「后续进展」里）：", "",
                          *table(["日期", "页面", "状态", "草稿"], rows), ""]
        now["docs"] = (f"**文档体检**：手写页面有 {errors} 个错误、{notes} 个提醒。[开发文档体检](#doc-health)" if docs["findings"]
                       else "**文档体检**：手写页面没有查出问题。")

    notes_part = [
        "## 口径 {#notes}", "",
        "- 这是一张视图，不是状态的来源：任务状态以代码仓库 `ops/tasks/` 台账为准，在途以运行目录的认领为准，"
        "决定以规划仓库已合并的 `docs/changes/` 与 `规划/` 为准。",
        "- 两个仓库采用的提交见「基线」。本机台账无法证明主干已合并。站内镜像读取本机规划工作树。",
        "- 「在途」只对台账里仍是待开工的任务生效：有会话认领，或状态文件已离开排队。合并后遗留的状态文件不计。",
        "- 开发线的放行名单在编排目录里，不在仓库里；本页只读取、不修改。",
        "- 本页随 `python3 scripts/sync-oink-docs.py` 的每次同步重新生成；`--serve` 运行期间约每分钟刷新一次。",
        "- 公告、标题、备注这类手写的文字，上页面之前会隐去网址、IP 与网卡地址、邮箱、手机号和几种常见令牌。这只是兜底，认得的写法有限："
        "不带 `https://` 的主机名只认常见后缀（`.com`、`.cn`、`.net` 这类两段起认，`.de`、`.jp` 这类国家后缀三段起才认）；"
        "`.app`、`.ai`、`.pro`、`.id`、`.me` 这类同时是文件扩展名或属性名的后缀不认，带下划线的主机名、用中文句号隔开的写法、"
        "中文域名（邮箱只认 `.中国`、`.公司` 这几种结尾）和名单之外的令牌格式也不认。反过来也会多隐："
        "四段点分的章节号或版本号（`5.2.1.3`）和地址分不开，紧跟在网址后面、中间没有空格的中文会一起隐去。"
        "真实的后台地址、账号和密钥不要写进公告和标题。",
        "",
    ]

    order = ("owner", "freeze", "orch", "running", "prs", "todo", "lines", "recent", "decisions", "docs", "baseline")
    now_part = ["## 现在的情况 {#now}", "", *[f"- {now[key]}" for key in order if key in now], ""]
    return "\n".join(head + now_part + owner_part + freeze_part + orch_part + running_part + prs_part + notices_part
                     + lines_part + todo_part + recent_part + decisions_part + docs_part + baseline_part + notes_part)


def read_owner(path: Path = OWNER_DATA) -> Dict[str, object]:
    """The owner's list and the steps to the first order; "error" says why it cannot be shown."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        steps = {step["id"] for step in data["steps"] if step["name"]}
        for item in data["todo"]:
            unknown = [ident for ident in item["steps"] if ident not in steps]
            if not item["title"] or not item["how"] or unknown:
                raise ValueError(f"「{item['title']}」缺内容，或指向不存在的步骤 {unknown}")
        for step in data["steps"]:
            if "done" in step and not step.get("evidence"):
                raise ValueError(f"步骤 {step['id']} 写了完成，但没有写证据")
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {"error": f"{path.name}：{error}", "todo": [], "steps": []}
    return {**data, "error": None}


def step_progress(kb, owner: Dict[str, object], entries: Dict[str, Dict[str, object]], runs: Path, known: bool,
                  now: datetime) -> List[Dict[str, str]]:
    """What each step looks like now. Merged code is never called done: only "done" with its evidence is."""
    waiting = {ident for item in owner["todo"] for ident in item["steps"]}
    rows = []
    for step in owner["steps"]:
        tasks = [entries.get(ident) for ident in step.get("tasks", [])]
        states = [task["state"] if task else None for task in tasks]
        if step.get("done"):
            text = f"✅ 完成（{step['done']}，{step['evidence']}）"
        elif tasks and (not known or None in states):
            text = "状态没读到"
        elif tasks and all(state == "done" for state in states):
            text = "代码已完成，" + ("等你" if step["id"] in waiting else "还没实测")
        elif "in_progress" in states:
            seen = [kb.last_activity(runs, ident) for ident, state in zip(step["tasks"], states) if state == "in_progress"]
            seen = max((at for at in seen if at), default=None)
            idle = max((now - seen).days, 0) if seen else None      # a log written while this ran is newer than `now`
            text = "在做，近况未知" if idle is None else f"⚠️ 停了 {idle} 天" if idle else "在做"
            if idle and step["id"] in waiting:
                text += "，等你"
        else:
            text = "等你" if step["id"] in waiting else "没开始"
        rows.append({"name": step["name"], "text": text, "done": bool(step.get("done"))})
    return rows


def render_now(data: Dict[str, object]) -> str:
    """One screen for the owner: what waits on them, and how far the first order is."""
    owner, steps = data["owner"], data["owner_steps"]
    out = ["---", "title: 现在要你做的事", "linkTitle: 现在要你做的事",
           "description: 负责人只看这一页：等你做的事和首单走到哪一步。由脚本生成。", "weight: 1",
           "generated_by: scripts/sync-dev-lanes.py", "---", "",
           STAMP_PREFIX + data["generated_at"].strftime("%Y-%m-%d %H:%M") + "，自动更新，不用维护。", ""]
    if owner["error"]:
        return "\n".join([*out, f"清单读取失败，请让代理修复：{free_cell(owner['error'], 200)}", ""])
    todo = owner["todo"]
    names = {step["id"]: step["name"] for step in owner["steps"]}
    out += [f"## 等你做的 {len(todo)} 件事 {{#todo}}" if todo else "## 现在没有等你做的事 {#todo}", ""]
    for number, item in enumerate(todo[:OWNER_MAX], 1):
        blocked = "、".join(names[ident] for ident in item["steps"])
        out += [f"{number}. **{free_cell(item['title'])}**", "", f"   {free_cell(item['how'], 200)}（卡着：{free_cell(blocked)}）", ""]
    if len(todo) > OWNER_MAX:
        out += [f"还有 {len(todo) - OWNER_MAX} 件没列出：清单最多 {OWNER_MAX} 件，请代理精简。", ""]
    out += ["## 首单走到哪一步 {#steps}", "", f"一共 {len(steps)} 步，做完 {sum(row['done'] for row in steps)} 步。", "",
            *table(["步骤", "现在"], [[free_cell(row["name"]), free_cell(row["text"], 120)] for row in steps]), ""]
    if data.get("owner_items"):
        out += [f"另有 {len(data['owner_items'])} 件不急的事，首单跑通后再定，现在不用看。"
                "[需要时看这里](/devlog/lanes/#owner-open)", ""]
    return "\n".join(out)


def same_page(old: str, new: str) -> bool:
    """Ignore ticking clocks, retaining the result and timing context of the fetch."""
    def normalize(text):
        return [re.sub(r"\d{4}-\d\d-\d\d |\d\d:\d\d(?::\d\d)?", "", line)
                if line.startswith(STAMP_PREFIX) else line for line in text.splitlines()]
    return normalize(old) == normalize(new)


def write_page(content: str, dest: Path = PAGE, *, _already_locked: bool = False) -> bool:
    """Write atomically; False when the page already says the same thing."""
    if not _already_locked and dest == PAGE:
        with load_script("sync_oink_docs", "sync-oink-docs.py").sync_process_lock():
            return write_page(content, dest, _already_locked=True)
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


def refresh(fetch: bool = True, dest: Path = PAGE, _already_locked: bool = False,
            **sources) -> Tuple[bool, Dict[str, object]]:
    """Read the publication mode and collect local data under the same lock as the final write."""
    sync = load_script("sync_oink_docs", "sync-oink-docs.py")
    if fetch and sources.get("prefetched_board") is None:
        sources["prefetched_board"] = prefetch_sources(sources.get("code_repo"), sources.get("runs_dir"))
    with contextlib.nullcontext() if _already_locked else sync.sync_process_lock():
        if not _already_locked:
            sources["sync_options"] = sync.published_options() or sources.get("sync_options")
        data = collect(fetch=fetch, **sources)
        write_page(render_now(data), dest.with_name(OWNER_PAGE), _already_locked=True)
        return write_page(render(data), dest, _already_locked=True), data


def count_summary(data: Dict[str, object]) -> str:
    ledger = data["ledger"]
    known = ledger["available"] and data["runs_available"]
    running = len(data["running"]) if known else "未知"
    todo = len(data["todo"]) if known and data["history_available"] and ledger.get("history_available") else "未知"
    merges = len(data["recent"]) if data["history_available"] else "未知"
    return f"在途 {running}，待开工 {todo}，近 {RECENT_DAYS} 天合并 {merges}"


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
        fetch_failed = not args.no_fetch and not repo.fetch()
        base = baseline(kb, kb.ROOT, repo.ref())
        problems, notes = drift_lines(base), drift_notes(base)
        cached = (base.get("remote") or {}).get("sha") or "未知"
        if fetch_failed:
            problems.append(f"拉取失败，未能核实远端，只比较了本机缓存的主干提交 {cached}")
        elif args.no_fetch:
            notes.append(f"本次没有拉取远端，比较基准为本机缓存的主干提交 {cached}")
        if not PAGE.is_file():
            problems.append("开发线总览页还没有生成：运行 python3 scripts/sync-dev-lanes.py")
        for text in problems:
            print(f"[lanes] WARN: {text}")
        for text in notes:
            print(f"[lanes] NOTE: {text}")
        if not problems:
            target = "缓存主干" if args.no_fetch else "远端主干"
            outcome = f"不落后{target}" if base.get("ahead") or base.get("dirty") else f"与{target}一致"
            print(f"[lanes] OK: 本机规划工作树{outcome}，开发线总览页已生成")
        return 1 if problems else 0

    if args.stdout:
        sys.stdout.write(render(collect(fetch=not args.no_fetch, **sources)))
        return 0
    changed, data = refresh(fetch=not args.no_fetch, **sources)
    print(f"[lanes] {'已更新' if changed else '无变化'}：{PAGE.relative_to(REPO_ROOT)}"
          f"（{count_summary(data)}）")
    for text in drift_lines(data["baseline"]):
        print(f"[lanes] WARN: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
