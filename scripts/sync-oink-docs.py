#!/usr/bin/env python3
"""Sync Couli's single-source-of-truth Markdown docs into the local OINK site.

Default mode (High-Signal Active Mode / 档位 1):
  - Keeps ALL documents registered as active (生效) in 规划/00 §7:
      * 规划/00–12, 08_业务规则/, 09_平台能力验证/ (07 down-ranked in search)
      * docs/adr/, docs/templates/ (down-ranked), docs/brand-integration.md,
        recent docs/changes/ (default 14 days from latest change) + pinned active changes
        + older records that dated hand-written pages still link to
      * design/ active brand specs (incl. design/brand/name.md), ui-rules/, page specs (down-ranked)
  - Excludes stale snapshots, proposals, frozen DSX plan, historical brand delivery/reviews,
    wireframes, and older already-merged changes (pass `--include-archive` for full archive).
  - Never swallows or drops non-dated active rules, bullet lists, or trailing scope clauses
    when collapsing/trimming pre-section revision walls.
  - Preserves underscores inside identifiers when generating page descriptions.
  - Serializes sync & build via cross-process file lock and atomic writes.

The mirror follows the working tree, not the remote: a checkout that lags the planning
repository's remote main shows decisions that are no longer the merged ones. Every sync
therefore compares the checkout with remote main and says so on the page itself — a banner
on the three section indexes, a callout on each page whose source is behind remote main,
carries unmerged edits, or does not exist there yet — and --check fails while the checkout
is behind. When this machine has no remote-main commit to compare with, every mirrored page
says that it could not be checked. Each sync also regenerates the dev-lane overview
(scripts/sync-dev-lanes.py -> site/content/devlog/lanes.md); a build stops when that fails,
and --check fails while the page is missing. --check also runs scripts/check-devlog.py over
the hand-written pages, and scripts/adr-index.py --check over the ADR headers and their index
(docs/adr/README.md, which becomes the landing page of the ADR section).

What --check writes: no site file. It does ask the remote for its main and stores the answer in
a private ref inside .git (refs/kanban/main); with --no-fetch it writes nothing at all, and it
then also runs on a checkout it may not write to.

Usage (from repository root):
  python3 scripts/sync-oink-docs.py                 # Sync high-signal active docs
  python3 scripts/sync-oink-docs.py --include-archive # Sync full historical archive
  python3 scripts/sync-oink-docs.py --check         # Verify sync, baseline drift, tables, the overview & hand-written pages
  python3 scripts/sync-oink-docs.py --build         # Sync + Hugo production build
  python3 scripts/sync-oink-docs.py --serve         # Sync + live watch + hugo serve (pages do not refresh themselves)
  python3 scripts/sync-oink-docs.py --serve --live-reload   # ... and let Hugo refresh open pages on every rebuild
  python3 scripts/sync-oink-docs.py --no-fetch      # Do not contact the remote (any mode)
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = REPO_ROOT / "site"
CONTENT_DIR = SITE_DIR / "content"
SYNCED_ASSETS_DIR = SITE_DIR / "static" / "synced-assets"
LOCK_FILE = SITE_DIR / ".sync-oink-docs.lock"
GITHUB_REPO_URL = "https://github.com/haoyu8962-netizen/couli"
GITHUB_BRANCH = "main"

MANAGED_SECTIONS = ("plan", "decisions", "design")
MIRROR_DIRS = ("规划", "docs", "design")            # working-tree folders the three sections are generated from
SECTION_SOURCE = {"plan": "规划", "decisions": "docs", "design": "design"}
SCRIPTS_DIR = Path(__file__).resolve().parent
LANES_PAGE = CONTENT_DIR / "devlog" / "lanes.md"    # written by sync-dev-lanes.py; hand-written pages link to it
LANES_REFRESH_SECONDS = 60.0                        # --serve: how often the dev-lane overview is regenerated
LANES_FETCH_SECONDS = 300.0                         # --serve: how often it asks the remotes for new commits
REFS_POLL_SECONDS = 5.0                             # --serve: how often HEAD and remote main are looked at
# What clears a lag. `git merge origin/main` alone is not enough: the fetch this script (and the board)
# does moves a private ref, not origin/main, so the merge would find nothing new.
PULL_ADVICE = "git pull --no-rebase origin main"
MIRROR_DATA = SITE_DIR / "data" / "mirror.json"     # generated: which hand-written pages are not on remote main

# Change records kept on the site after they age out of the default window: the ones the
# first-loop scope hangs on, which the standing acceptance pages point at as their source. The
# list is hand-picked on purpose — 规划/10 and 规划/11 cite some fifty older records, several of
# them reversed since, and pinning every cited record would bring superseded decisions back into
# the "current" view. Other cited records are linked to GitHub instead. A name here that no
# longer exists is reported on every sync; scripts/check-devlog.py warns when a standing page
# links to a record that is not pinned. A record that a dated hand-written page links to stays
# as well (cited_by_dated_pages): a snapshot is not rewritten later, so its links would break as
# soon as newer records moved the window on.
PINNED_ACTIVE_CHANGES: Set[str] = {
    "docs/changes/20261114-提现免二次验证.md",
    "docs/changes/20261202-首单闭环聚焦与冻结.md",
    "docs/changes/20261203-后台运营增强排期.md",       # the 28 back-office items and their three batches (frozen list C1)
    "docs/changes/20261205-生产内测起单机.md",         # production beta on one machine (acceptance items A6, A7)
}

# A link to one change record, in every spelling scripts/check-devlog.py accepts for a page of this site.
CHANGE_LINK = re.compile(r"\]\(\s*<?(?:/|(?:\.\./)+)(decisions/changes/[^/\s()<>#?]+/[^/\s()<>#?]+)", re.IGNORECASE)

IMAGE_EXTS: Set[str] = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"}

# Explicit, stable ASCII slugs and sidebar labels for 规划/
PLAN_EXPLICIT: Dict[str, Tuple[str, int, str]] = {
    "规划/00_总览与决策.md": ("plan/00-overview.md", 10, "00 总览与决策"),
    "规划/01_需求规划.md": ("plan/01-requirements.md", 20, "01 需求规划"),
    "规划/02_系统架构.md": ("plan/02-system-architecture.md", 30, "02 系统架构"),
    "规划/03_前端架构.md": ("plan/03-frontend-architecture.md", 40, "03 前端架构"),
    "规划/04_数据模型与契约.md": ("plan/04-data-contracts.md", 50, "04 数据模型与契约"),
    "规划/05_里程碑与任务拆分.md": ("plan/05-milestones-tasks.md", 60, "05 里程碑与任务拆分"),
    "规划/06_待补信息清单.md": ("plan/06-open-questions.md", 70, "06 待补信息清单"),
    "规划/07_功能对照清单.md": ("plan/07-feature-comparison.md", 80, "07 功能对照清单"),
    "规划/08_业务规则/README.md": ("plan/08-rules/_index.md", 90, "08 业务规则"),
    "规划/08_业务规则/02_PROD_商品身份与标识.md": ("plan/08-rules/02-prod.md", 20, "02 商品身份（PROD）"),
    "规划/08_业务规则/03_PRICE_价格口径与展示.md": ("plan/08-rules/03-price.md", 30, "03 价格口径（PRICE）"),
    "规划/08_业务规则/04_ATTR_订单归属与归因.md": ("plan/08-rules/04-attr.md", 40, "04 订单归因（ATTR）"),
    "规划/08_业务规则/05_CALC_返利计算与分账.md": ("plan/08-rules/05-calc.md", 50, "05 返利计算（CALC）"),
    "规划/08_业务规则/06_FUND_资金状态与账务.md": ("plan/08-rules/06-fund.md", 60, "06 资金账务（FUND）"),
    "规划/08_业务规则/07_WDR_提现与打款.md": ("plan/08-rules/07-wdr.md", 70, "07 提现打款（WDR）"),
    "规划/08_业务规则/08_AI_权限与数据来源.md": ("plan/08-rules/08-ai.md", 80, "08 AI 权限（AI）"),
    "规划/08_业务规则/09_WATCH_订阅提醒.md": ("plan/08-rules/09-watch.md", 90, "09 订阅提醒（WATCH）"),
    "规划/08_业务规则/10_ID_身份授权与合规.md": ("plan/08-rules/10-id.md", 100, "10 身份合规（ID）"),
    "规划/08_业务规则/11_INV_邀请与分销.md": ("plan/08-rules/11-inv.md", 110, "11 邀请分销（INV）"),
    "规划/08_业务规则/12_TEXT_话术与格式.md": ("plan/08-rules/12-text.md", 120, "12 话术格式（TEXT）"),
    "规划/08_业务规则/13_命名与编码对照.md": ("plan/08-rules/13-naming.md", 130, "13 命名与编码对照"),
    "规划/08_业务规则/14_待决策汇总.md": ("plan/08-rules/14-pending-decisions.md", 140, "14 待决策汇总"),
    "规划/08_业务规则/15_待验证汇总.md": ("plan/08-rules/15-pending-checks.md", 150, "15 待验证汇总"),
    "规划/08_业务规则/16_PAY_收款与支付.md": ("plan/08-rules/16-pay.md", 160, "16 收款支付（PAY）"),
    "规划/09_平台能力验证/README.md": ("plan/09-platform-capabilities/_index.md", 100, "09 平台能力验证"),
    "规划/09_平台能力验证/2_TB_淘宝.md": ("plan/09-platform-capabilities/02-taobao.md", 20, "02 淘宝（TB）"),
    "规划/09_平台能力验证/3_JD_京东.md": ("plan/09-platform-capabilities/03-jd.md", 30, "03 京东（JD）"),
    "规划/09_平台能力验证/4_PDD_拼多多.md": ("plan/09-platform-capabilities/04-pdd.md", 40, "04 拼多多（PDD）"),
    "规划/09_平台能力验证/4_PDD_附_开放平台接入.md": ("plan/09-platform-capabilities/04-pdd-open.md", 45, "04 附 · 拼多多开放平台"),
    "规划/09_平台能力验证/4A_MT_美团.md": ("plan/09-platform-capabilities/04a-meituan.md", 48, "04A 美团（MT）"),
    "规划/09_平台能力验证/5_X_跨平台与系统.md": ("plan/09-platform-capabilities/05-cross-platform.md", 50, "05 跨平台与系统（X）"),
    "规划/09_平台能力验证/开发资料准备.md": ("plan/09-platform-capabilities/dev-materials.md", 90, "开发资料准备"),
    "规划/10_首个完整流程验收用例.md": ("plan/10-e2e-acceptance.md", 110, "10 首个完整流程验收"),
    "规划/11_开发协作与自主推进.md": ("plan/11-collaboration.md", 120, "11 开发协作与自主推进"),
    "规划/12_关键流程与状态图.md": ("plan/12-diagrams.md", 130, "12 关键流程与状态图"),
}

DATE_HEAD_RE = re.compile(r"^(202\d-\d{2}-\d{2})(.*)$")

# The change notes that used to open each planning file sit at its end since 2026-12-23, under this heading
# (scripts/check-doc-size.py keeps them from growing); a sentence where they were points at it.
NOTES_APPENDIX = "## 附：历次变更说明"
NOTES_POINTER = re.compile(r"^原先写在这里的 \d+ 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」")


class SyncCollisionError(RuntimeError):
    """The inputs cannot be published as one consistent mirror."""


@dataclass(frozen=True)
class SyncOptions:
    include_archive: bool = False
    changes_days: int = 14
    max_revisions: int = 3
    lanes: bool = False      # --serve: keep the dev-lane overview fresh from the watch loop
    fetch: bool = True       # ... and let it ask the remotes for new commits
    live_reload: bool = False    # --serve: let Hugo refresh every open page on each rebuild


def sync_profile(opts: SyncOptions) -> Dict[str, object]:
    """Only settings that affect the published pages, including draft links on the preview."""
    return {"include_archive": opts.include_archive, "changes_days": opts.changes_days,
            "max_revisions": opts.max_revisions, "lanes": opts.lanes}


def published_options() -> Optional[SyncOptions]:
    """Read the last completed publication, never take network settings from the data file."""
    try:
        profile = json.loads(MIRROR_DATA.read_text(encoding="utf-8"))["profile"]
        opts = SyncOptions(include_archive=profile["include_archive"], changes_days=profile["changes_days"],
                           max_revisions=profile["max_revisions"], lanes=profile["lanes"], fetch=False)
        if (isinstance(opts.include_archive, bool) and isinstance(opts.lanes, bool)
                and type(opts.changes_days) is int and opts.changes_days > 0
                and type(opts.max_revisions) is int and opts.max_revisions >= 0):
            return opts
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


@contextlib.contextmanager
def preview_profile(opts: SyncOptions) -> Iterator[None]:
    """Concurrent previews may share a mirror only when restoring the same profile."""
    path = LOCK_FILE.with_name(".sync-oink-preview.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", encoding="utf-8") as handle:
        profile = json.dumps(sync_profile(opts), sort_keys=True)
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            handle.truncate(0)
            handle.write(profile)
            handle.flush()
        # A conversion from exclusive to shared is not atomic on every platform.
        fcntl.flock(handle, fcntl.LOCK_SH)
        handle.seek(0)
        if handle.read() != profile:
            raise SyncCollisionError("已有不同收录范围的预览在使用此目录。请用相同选项，或先停止原预览。")
        yield


@dataclass
class DocSpec:
    source_rel: str
    target_rel: str  # relative to site/content/
    weight: int
    link_title: Optional[str] = None
    date: Optional[str] = None
    extra_fm: Dict[str, object] = field(default_factory=dict)


@contextlib.contextmanager
def sync_process_lock(read_only: bool = False) -> Iterator[None]:
    """Cross-process exclusive lock covering sync, cleanup, and production build.

    `read_only` is for a check, which writes nothing, the lock file included: it opens the file a
    sync left behind and waits for a running sync like any other caller, but where there is no such
    file yet, or it cannot be read, it goes on without the lock instead of creating one — nothing on
    this side can be half-written by it. (A check that starts while the first sync ever is still
    writing can therefore report a mismatch; running it again settles that.)
    """
    try:
        if read_only:
            fh = open(LOCK_FILE, "r", encoding="utf-8")
        else:
            LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
            fh = open(LOCK_FILE, "a+", encoding="utf-8")
    except OSError:
        if not read_only:
            raise
        yield
        return
    with fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def keep_file_mode(tmp_name: str, dest: Path) -> None:
    """mkstemp creates 0600; give the file the mode it had, or the umask default for a new one."""
    if dest.exists():
        shutil.copymode(dest, tmp_name)
    else:
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp_name, 0o666 & ~umask)


def atomic_write_text(dest: Path, content: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", suffix=".md", dir=str(dest.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        keep_file_mode(tmp_name, dest)
        os.replace(tmp_name, dest)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def yaml_str(val: str) -> str:
    return json.dumps(val, ensure_ascii=False)


def short_hash(text: str, length: int = 6) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:length]


def ascii_slug(raw: str, fallback_seed: str) -> str:
    ascii_part = re.sub(r"[^a-zA-Z0-9]+", "-", raw).strip("-").lower()
    if ascii_part and len(ascii_part) >= 3:
        if re.search(r"[^\x00-\x7f]", raw):
            return f"{ascii_part[:36]}-{short_hash(fallback_seed, 5)}"
        return ascii_part[:48]
    return short_hash(fallback_seed, 8)


def target_to_url(target_rel: str) -> str:
    rel = target_rel.replace("\\", "/")
    if rel.endswith("/_index.md"):
        return "/" + rel[: -len("_index.md")]
    if rel == "_index.md":
        return "/"
    if rel.endswith(".md"):
        return "/" + rel[: -len(".md")] + "/"
    return "/" + rel


def extract_git_lastmod() -> Dict[str, str]:
    """Source path -> time of its last commit; empty when git cannot say."""
    lastmod: Dict[str, str] = {}
    current_date: Optional[str] = None
    for line in (git_read("log", "--format=__COMMIT__%cI", "--name-only", "--", *MIRROR_DIRS) or "").splitlines():
        if line.startswith("__COMMIT__"):
            current_date = line[len("__COMMIT__") :].strip()
        elif line.strip() and current_date:
            lastmod.setdefault(line.strip(), current_date)
    return lastmod


def extract_title_and_body(content: str, fallback_title: str) -> Tuple[str, str]:
    text = content.replace("\r\n", "\n")
    lines = text.split("\n")

    idx = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                idx = i + 1
                break

    while idx < len(lines) and not lines[idx].strip():
        idx += 1

    title = fallback_title
    if idx < len(lines):
        m = re.match(r"^#\s+(.+?)\s*$", lines[idx])
        if m:
            title = m.group(1).strip()
            idx += 1
            while idx < len(lines) and not lines[idx].strip():
                idx += 1

    body = "\n".join(lines[idx:]).rstrip() + "\n"
    return title, body


# `code`, or ``code with a ` in it``. A backtick after a backslash is text and opens no span.
CODE_SPAN = re.compile(r"(?<![`\\])(`+)(?!`)(.+?)(?<!`)\1(?!`)")


def as_code(text: str) -> str:
    """`text` written as a Markdown code span, fenced with one backtick more than it holds in a row."""
    fence = "`" * (max((len(run) for run in re.findall(r"`+", text)), default=0) + 1)
    pad = " " if text[:1] == "`" or text[-1:] == "`" else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def clean_markdown_inline(text: str, keep_code: Optional[Callable[[str], bool]] = None) -> str:
    """Strip Markdown inline formatting while strictly preserving underscores inside identifiers. A code span
    loses its backticks too, unless `keep_code` says of its text that it has to stay code."""
    # Park inline code spans behind placeholders: snake_case / ENV_VARS / operators stay intact, and a
    # link or bold run that contains code is still seen whole by the patterns below.
    spans: List[str] = []

    def _park(match: "re.Match[str]") -> str:
        inner = match.group(2)
        if inner[:1] == " " and inner[-1:] == " " and inner.strip():
            inner = inner[1:-1]                 # the one space each side that makes room for a backtick at the edge
        spans.append(as_code(inner) if keep_code is not None and keep_code(inner) else inner)
        return f"\x00{len(spans) - 1}\x00"

    s = CODE_SPAN.sub(_park, text)
    s = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    # Only strip paired Markdown emphasis / strikethrough markers (never intra-word underscores)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"~~([^~]+)~~", r"\1", s)
    s = re.sub(r"(?<!\w)\*([^*\s][^*]*?)\*(?!\w)", r"\1", s)
    s = re.sub(r"(?<!\w)__([^_\s][^_]*?)__(?!\w)", r"\1", s)
    s = re.sub(r"(?<!\w)_([^_\s][^_]*?)_(?!\w)", r"\1", s)
    s = re.sub(r"\x00(\d+)\x00", lambda match: spans[int(match.group(1))], s)
    return re.sub(r"\s+", " ", s).strip()


def fence_marker(stripped: str) -> Optional[str]:
    """The run of backticks or tildes that opens a fenced code block on this (left-stripped) line. A line that
    opens with backticks and has more of them further on ("```a``` 说明") is a paragraph that starts with a
    code span, not a fence."""
    match = re.match(r"^(`{3,}|~{3,})", stripped)
    if not match or match.group(1)[0] == "`" and "`" in stripped[match.end():]:
        return None
    return match.group(1)


def closes_fence(stripped: str, opener: str) -> bool:
    """A closing fence uses the opener's character, is at least as long, and carries nothing else."""
    run = len(stripped) - len(stripped.lstrip(opener[0]))
    return run >= len(opener) and stripped[run:].strip() == ""


def extract_description(body: str, fallback: str) -> str:
    fence: Optional[str] = None
    in_details = False
    para_lines: List[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if fence is not None:
            if closes_fence(stripped, fence):
                fence = None
            continue
        opener = fence_marker(stripped)
        if opener is not None:                  # a code block is no summary, and the paragraph above it ends here
            if para_lines:
                break
            fence = opener
            continue
        if stripped.startswith("> [!DETAILS]"):
            in_details = True
            continue
        if in_details:
            if stripped.startswith(">"):
                continue
            in_details = False
        if not stripped:
            if para_lines:
                break
            continue
        if stripped.startswith(("#", "|", "---", "***", "<!--", "<", "{{<")):
            if para_lines:
                break
            continue
        if stripped.startswith(">"):
            candidate = stripped.lstrip(">").strip()
            if not candidate or candidate.startswith("[!"):
                if para_lines:
                    break
                continue
            if re.match(r"^(?:[←↩]\s*)?返回\s*\[?README", candidate):
                continue
            para_lines.append(candidate)
            continue
        if re.match(r"^(?:[←↩]\s*)?返回\s*\[?README", stripped) or NOTES_POINTER.match(stripped):
            continue
        if re.match(r"^[-*+]\s+", stripped) or re.match(r"^\d+\.\s+", stripped):
            if para_lines:
                break
            continue
        para_lines.append(stripped)

    if not para_lines:
        return fallback
    # The theme renders a description as Markdown (page lead, section cards) and hands it out as it is in
    # llms.txt, index.md and navigation.json. Code that holds an angle bracket keeps its backticks: bare,
    # `convert.enabled.<platform>` would be read as an HTML tag and its text not shown, and written as an entity
    # it would show as "&lt;" in the plain-text outputs. Code that holds a backtick keeps them too: bare, that
    # backtick would pair with the next one and turn the text between them into code.
    desc = clean_markdown_inline(" ".join(para_lines), keep_code=lambda code: "<" in code or "`" in code)
    if len(desc) > 120:
        cut = 117
        for span in CODE_SPAN.finditer(desc):
            if span.start() < cut < span.end():
                cut = span.start()              # not through a code span: without its closing backticks it is no code
                break
        desc = desc[:cut].rstrip("，。；：、 ") + "…"
    return desc or fallback


def parse_date_prefix(name: str) -> Optional[str]:
    m = re.match(r"^(\d{4})(\d{2})(\d{2})[-_]", name)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return None


def parse_iso_date(date_str: str) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(date_str)
    except ValueError:
        return None


def make_short_link_title(stem: str, title: str, date_str: Optional[str]) -> str:
    if date_str:
        rest = re.sub(r"^\d{8}[-_]+", "", stem).strip()
        if rest:
            return f"{date_str[5:]} · {rest}"
    cleaned = re.sub(r"^返利\s*App\s*规划文档\s*[·•]\s*", "", title).strip()
    cleaned = re.sub(r"^变更记录\s*[·•]\s*\d{4}-\d{2}-\d{2}\s*[·•]\s*", "", cleaned).strip()
    cleaned = re.sub(r"^变更[：:]\s*", "", cleaned).strip()
    return cleaned if len(cleaned) <= 42 else cleaned[:40] + "…"


ADR_TAGS_LINE = re.compile(r"^- 标签[：:]\s*(.+)$", re.MULTILINE)


def adr_search_keywords(path: Path) -> Dict[str, object]:
    """The 标签 line of an ADR's header (docs/templates/adr.md) as the page's search keywords."""
    try:
        head = path.read_text(encoding="utf-8").split("\n## ", 1)[0]
    except OSError:
        return {}
    found = ADR_TAGS_LINE.search(head)
    if not found:
        return {}
    tags = [tag.strip() for tag in re.split(r"[、,，]", found.group(1)) if tag.strip()]
    # Quoted one by one: a tag may hold a colon or a bracket, which a bare YAML flow list would misread.
    return {"search_keywords": [yaml_str(tag) for tag in tags]} if tags else {}


def collect_doc_specs(opts: SyncOptions) -> Tuple[List[DocSpec], Dict[str, Dict[str, object]], Dict[str, int]]:
    specs: List[DocSpec] = []
    skipped_counts: Dict[str, int] = {}

    def _skip(reason: str) -> None:
        skipped_counts[reason] = skipped_counts.get(reason, 0) + 1

    plan_outputs = (
        ["HTML", "RSS", "print", "markdown", "LLMSFULL"]
        if opts.include_archive
        else ["HTML", "RSS", "print", "markdown"]
    )
    design_outputs = (
        ["HTML", "RSS", "print", "markdown", "LLMSFULL"]
        if opts.include_archive
        else ["HTML", "RSS", "print", "markdown"]
    )

    if opts.include_archive:
        plan_intro = (
            "> [!NOTE] 自动同步自 `规划/`（全量归档模式）\n"
            "> 收录全部规划文档及完整历史修订记录。AI Agent 建议优先通过 [`/navigation.json`](/navigation.json) 与 [`/llms.txt`](/llms.txt) 按单页 `index.md` 精准读取。\n"
        )
        decisions_intro = (
            "> [!NOTE] 自动同步自 `docs/`（全量归档模式）\n"
            "> 收录全部 ADR、全部历史变更记录、专题提案、调研快照、协作模板与专项计划。\n"
        )
        changes_desc = "按月份倒序归档的全部变更决议与影响评估。"
    else:
        rev_note = (
            "已剥离顶部历史修订墙（完整历史保留在源文件）"
            if opts.max_revisions == 0
            else f"各页的修订列表（顶部，或末尾的「附：历次变更说明」）默认仅保留最近 {opts.max_revisions} 条（完整历史保留在源文件）"
        )
        plan_intro = (
            "> [!NOTE] 自动同步自 `规划/`（高信噪比现行模式）\n"
            f"> 完整保留 `规划/00` §7 登记的全部生效规划与规则文档，{rev_note}。\n"
            "> AI Agent 建议先读 [`/decisions/`](/decisions/) 的决议，再经 [`/llms.txt`](/llms.txt) 或 [`/navigation.json`](/navigation.json) 按单页 `index.md` 精准读取。"
            "本站镜像的是本机工作树：与远端主干不一致的页面会在页首标出，整体情况见 [开发线总览](/devlog/lanes/#baseline)。\n"
        )
        decisions_intro = (
            "> [!NOTE] 自动同步自 `docs/`（高信噪比现行模式）\n"
            f"> 收录全部 ADR、最新一份变更记录往前 {opts.changes_days} 天内的变更与首单关键置顶决议、已登记生效的协作模板（搜索降权）与品牌接入指南；10 月旧调研快照、历史提案、已冻结 DSX 计划与更早历史变更默认不入站（加 `--include-archive` 可查看全量）。带日期的页面还链着的旧变更记录也会留下，它们只说明当时的依据，现行规则以 `规划/` 为准。\n"
        )
        changes_desc = (f"最新一份变更记录往前 {opts.changes_days} 天内的变更、首单关键置顶的决议，以及带日期的页面还链着的旧记录"
                        "（按月份分组，URL 与归档模式一致）。旧记录只说明当时的依据，现行规则以 规划/ 为准。")

    sections: Dict[str, Dict[str, object]] = {
        "plan/_index.md": {
            "title": "规划与业务规则",
            "linkTitle": "规划与规则",
            "description": "凑狸（Couli）当前生效的产品规划、前后端架构、数据契约、BR 业务规则与平台实测能力。",
            "weight": 10,
            "icon": "fa-solid fa-compass",
            "sidebar_root_for": "self",
            "synthetic_section": True,
            "outputs": plan_outputs,
            "cascade": {"type": "docs", "page_width": "wide", "search_boost": 1.3},
            "intro": plan_intro,
        },
        "decisions/_index.md": {
            "title": "架构决策与近期变更" if not opts.include_archive else "架构决策与变更归档",
            "linkTitle": "架构与变更",
            "description": "已锁定的技术栈 ADR、近期生效的关键变更决议、生效协作模板与品牌跨端接入指南。",
            "weight": 20,
            "icon": "fa-solid fa-code-branch",
            "sidebar_root_for": "self",
            "synthetic_section": True,
            "outputs": ["HTML", "RSS", "print", "markdown", "LLMSFULL"],
            "cascade": {"type": "docs", "page_width": "wide", "search_boost": 1.4},
            "intro": decisions_intro,
        },
        "decisions/adr/_index.md": {
            "title": "架构决策记录（ADR）",
            "linkTitle": "ADR 架构决策",
            "description": "已锁定的技术栈、托管、密钥与 CI 基础设施决策记录。",
            "weight": 10,
            "icon": "fa-solid fa-landmark",
            "synthetic_section": True,
            "section_index": "list",
        },
        "decisions/changes/_index.md": {
            "title": "近期变更决议" if not opts.include_archive else "变更记录与影响评估",
            "linkTitle": "近期变更" if not opts.include_archive else "变更记录",
            "description": changes_desc,
            "weight": 20,
            "icon": "fa-solid fa-clock-rotate-left",
            "synthetic_section": True,
            "sidebar_expanded": True if not opts.include_archive else False,
            "section_index": "cards",
        },
        "decisions/templates/_index.md": {
            "title": "协作与交付模板",
            "linkTitle": "文档模板",
            "description": "在 规划/00 §7 登记为生效的任务简报、交接单、页面规格、台账与视觉验收模板（搜索已降权）。",
            "weight": 30,
            "icon": "fa-solid fa-file-lines",
            "synthetic_section": True,
            "sidebar_expanded": False,
            "section_index": "list",
            "cascade": {"search_boost": 0.5},
        },
        "decisions/guides/_index.md": {
            "title": "接入指南" if not opts.include_archive else "跨端接入与专项计划",
            "linkTitle": "接入指南",
            "description": "品牌跨端接入指南与现行工程指引。",
            "weight": 40,
            "icon": "fa-solid fa-compass-drafting",
            "synthetic_section": True,
            "section_index": "list",
        },
        "design/_index.md": {
            "title": "品牌设计与页面规范",
            "linkTitle": "设计与页面",
            "description": "现行环尾品牌资产、设计令牌、三端 UI 规范与 App / 管理后台有效页面规格。",
            "weight": 30,
            "icon": "fa-solid fa-palette",
            "sidebar_root_for": "self",
            "synthetic_section": True,
            "outputs": design_outputs,
            "cascade": {"type": "docs", "page_width": "wide", "search_boost": 0.9},
        },
        "design/brand/_index.md": {
            "title": "品牌资产与设计令牌",
            "linkTitle": "品牌与令牌",
            "description": "品牌命名包名登记、Logo、App 图标、语义配色、设计令牌与视觉素材说明。",
            "weight": 10,
            "icon": "fa-solid fa-swatchbook",
            "synthetic_section": True,
            "section_index": "list",
        },
        "design/ui-rules/_index.md": {
            "title": "三端 UI 规范",
            "linkTitle": "三端 UI 规范",
            "description": "iOS、Android 与鸿蒙三端原生界面与交互适配规则。",
            "weight": 20,
            "icon": "fa-solid fa-mobile-screen",
            "synthetic_section": True,
            "section_index": "list",
        },
        "design/specs/_index.md": {
            "title": "页面设计规格",
            "linkTitle": "页面规格",
            "description": "按 App 客户端与管理后台分组的页面高保真交互规格（搜索已适度降权，避免压过核心业务规则）。",
            "weight": 30,
            "icon": "fa-solid fa-window-restore",
            "synthetic_section": True,
            "sidebar_expanded": False,
            "section_index": "cards",
            "cascade": {"search_boost": 0.4},
        },
        "design/specs/app/_index.md": {
            "title": "App 客户端页面规格",
            "linkTitle": "App 页面规格",
            "description": "用户端首页、商品详情、订单、收益、提现与 Agent 对话页面规格。",
            "weight": 10,
            "icon": "fa-solid fa-mobile",
            "synthetic_section": True,
            "sidebar_expanded": False,
            "section_index": "list",
        },
        "design/specs/admin/_index.md": {
            "title": "管理后台页面规格",
            "linkTitle": "后台页面规格",
            "description": "运营看板、订单、财务结算、提现审批、协议版本、对账与风控页面规格。",
            "weight": 20,
            "icon": "fa-solid fa-table-columns",
            "synthetic_section": True,
            "sidebar_expanded": False,
            "section_index": "list",
        },
    }

    if opts.include_archive:
        sections.update(
            {
                "decisions/proposals/_index.md": {
                    "title": "专题设计提案",
                    "linkTitle": "设计提案",
                    "description": "Agent 系统设计与评测、TypeSafe Jev 接入等专题方案。",
                    "weight": 50,
                    "icon": "fa-solid fa-lightbulb",
                    "synthetic_section": True,
                    "section_index": "list",
                },
                "decisions/research/_index.md": {
                    "title": "调研与核查笔记",
                    "linkTitle": "调研笔记",
                    "description": "竞品对照、业界实践参考、阶段核查与架构评估记录。",
                    "weight": 60,
                    "icon": "fa-solid fa-microscope",
                    "synthetic_section": True,
                    "section_index": "list",
                },
                "design/wireframes/_index.md": {
                    "title": "线框与结构稿",
                    "linkTitle": "线框稿",
                    "description": "关键页面线框说明与后台模块信息架构草图。",
                    "weight": 40,
                    "icon": "fa-solid fa-object-group",
                    "synthetic_section": True,
                    "section_index": "list",
                },
                "design/references/_index.md": {
                    "title": "交互参考与证据索引",
                    "linkTitle": "交互参考",
                    "description": "设计模式参考资料与外部竞品截图证据索引。",
                    "weight": 50,
                    "icon": "fa-solid fa-bookmark",
                    "synthetic_section": True,
                    "section_index": "list",
                },
            }
        )

    # 1. 规划/ (retain all active docs registered in 00 §7; down-rank 07 in search)
    plan_dir = REPO_ROOT / "规划"
    if plan_dir.is_dir():
        for path in sorted(plan_dir.rglob("*.md")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel in PLAN_EXPLICIT:
                target_rel, weight, link_title = PLAN_EXPLICIT[rel]
                extra: Dict[str, object] = {}
                if target_rel == "plan/08-rules/_index.md":
                    extra = {"icon": "fa-solid fa-scale-balanced", "section_index": "list"}
                elif target_rel == "plan/09-platform-capabilities/_index.md":
                    extra = {"icon": "fa-solid fa-plug-circle-check", "section_index": "list"}
                elif target_rel == "plan/07-feature-comparison.md":
                    extra = {"search_boost": 0.5}
                specs.append(DocSpec(rel, target_rel, weight, link_title=link_title, extra_fm=extra))
            else:
                sub = path.relative_to(plan_dir).as_posix()
                parts = sub.split("/")
                m_num = re.match(r"^(\d+)", path.stem)
                weight = int(m_num.group(1)) * 10 + 5 if m_num else 500
                if len(parts) == 1:
                    target_rel = f"plan/{ascii_slug(path.stem, rel)}.md"
                elif parts[0] == "08_业务规则":
                    target_rel = f"plan/08-rules/{ascii_slug(path.stem, rel)}.md"
                elif parts[0] == "09_平台能力验证":
                    target_rel = f"plan/09-platform-capabilities/{ascii_slug(path.stem, rel)}.md"
                else:
                    folder_slug = ascii_slug(parts[0], parts[0])
                    target_rel = f"plan/{folder_slug}/{ascii_slug(path.stem, rel)}.md"
                specs.append(DocSpec(rel, target_rel, weight))

    # 2. docs/
    docs_dir = REPO_ROOT / "docs"
    change_months: Dict[str, int] = {}
    if docs_dir.is_dir():
        changes_dir = docs_dir / "changes"
        # Match site/hugo.yml (Asia/Shanghai). Hugo omits future pages even in archive mode.
        today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
        change_dates: List[dt.date] = []
        if changes_dir.is_dir():
            for p in changes_dir.glob("*.md"):
                ds = parse_date_prefix(p.stem)
                parsed_d = parse_iso_date(ds) if ds else None
                if parsed_d and parsed_d <= today:
                    change_dates.append(parsed_d)
        latest_change_date = max(change_dates, default=today)
        cutoff_date = latest_change_date - dt.timedelta(days=opts.changes_days)
        cited = cited_by_dated_pages()

        for path in sorted(docs_dir.rglob("*.md")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            sub = path.relative_to(docs_dir).as_posix()
            parts = sub.split("/")
            date_str = parse_date_prefix(path.stem)
            parsed_d = parse_iso_date(date_str) if date_str else None
            if parsed_d and parsed_d > today:
                _skip("docs/future")
                continue

            if parts[0] == "adr" and len(parts) == 2:
                if path.name == "README.md":
                    # The index scripts/adr-index.py keeps is the landing page of the ADR section.
                    specs.append(
                        DocSpec(
                            rel,
                            "decisions/adr/_index.md",
                            10,
                            link_title="ADR 架构决策",
                            extra_fm={"icon": "fa-solid fa-landmark", "section_index": "list"},
                        )
                    )
                    continue
                m_adr = re.match(r"^(\d+)", path.stem)
                num = int(m_adr.group(1)) if m_adr else 999
                slug = f"adr-{num:04d}" if m_adr else ascii_slug(path.stem, rel)
                specs.append(DocSpec(rel, f"decisions/adr/{slug}.md", num * 10, date=date_str,
                                     extra_fm=adr_search_keywords(path)))
            elif parts[0] == "changes" and len(parts) == 2:
                month = date_str[:7] if date_str else "undated"
                slug = (
                    f"{date_str.replace('-', '')}-{ascii_slug(path.stem[9:], rel)}"
                    if date_str
                    else ascii_slug(path.stem, rel)
                )
                # Keep identical monthly URL across both default and archive modes (fixes P2-01)
                target_rel = f"decisions/changes/{month}/{slug}.md"
                if not opts.include_archive and rel not in PINNED_ACTIVE_CHANGES:
                    if (not parsed_d or parsed_d < cutoff_date) and target_to_url(target_rel) not in cited:
                        _skip("docs/changes_older")
                        continue
                change_months[month] = change_months.get(month, 0) + 1
                day_num = int(date_str.replace("-", "")) if date_str else 0
                weight = max(1, 30000000 - day_num)
                specs.append(DocSpec(rel, target_rel, weight, date=date_str))
            elif parts[0] == "proposals" and len(parts) == 2:
                if not opts.include_archive:
                    _skip("docs/proposals_archive")
                    continue
                slug = (
                    f"{date_str.replace('-', '')}-{ascii_slug(path.stem[9:], rel)}"
                    if date_str
                    else ascii_slug(path.stem, rel)
                )
                specs.append(DocSpec(rel, f"decisions/proposals/{slug}.md", 10, date=date_str))
            elif parts[0] == "research" and len(parts) == 2:
                if not opts.include_archive:
                    _skip("docs/research_archive")
                    continue
                slug = (
                    f"{date_str.replace('-', '')}-{ascii_slug(path.stem[9:], rel)}"
                    if date_str
                    else ascii_slug(path.stem, rel)
                )
                day_num = int(date_str.replace("-", "")) if date_str else 0
                weight = max(1, 30000000 - day_num)
                specs.append(DocSpec(rel, f"decisions/research/{slug}.md", weight, date=date_str))
            elif parts[0] == "templates" and len(parts) == 2:
                # Retain active templates registered in 00 §7 (down-ranked via section cascade)
                slug = ascii_slug(path.stem, rel)
                specs.append(DocSpec(rel, f"decisions/templates/{slug}.md", 10))
            elif parts[0] in ("changes", "proposals", "research") and len(parts) > 2 and not opts.include_archive:
                # A file kept in a subfolder of these three is an archived record; falling through to the
                # guides branch would publish it as current guidance, past the window and the archive filter.
                _skip(f"docs/{parts[0]}_nested")
                continue
            else:
                if not opts.include_archive and path.name == "design-standard-fix-program.md":
                    _skip("docs/frozen_dsx_program")
                    continue
                slug = ascii_slug(path.stem, rel)
                specs.append(DocSpec(rel, f"decisions/guides/{slug}.md", 10, date=date_str))

    for idx, month in enumerate(sorted(change_months.keys(), reverse=True), start=1):
        count = change_months[month]
        sections[f"decisions/changes/{month}/_index.md"] = {
            "title": f"{month} 变更记录",
            "linkTitle": f"{month}（{count}）",
            "description": f"{month} 期间收录的 {count} 份变更决议与影响评估。",
            "weight": idx * 10,
            "synthetic_section": True,
            "sidebar_expanded": (idx == 1 and not opts.include_archive),
            "section_index": "list",
        }

    # 3. design/
    design_dir = REPO_ROOT / "design"
    if design_dir.is_dir():
        for path in sorted(design_dir.rglob("*.md")):
            if "_archive" in path.parts:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            sub = path.relative_to(design_dir).as_posix()
            parts = sub.split("/")

            if not opts.include_archive:
                if parts[0] in ("wireframes", "references"):
                    _skip(f"design/{parts[0]}_archive")
                    continue
                # Keep design/brand/name.md (active package names & URL schemes), exclude old deliveries/reviews
                if parts[0] == "brand" and rel != "design/brand/name.md":
                    _skip("design/brand_archive")
                    continue

            if sub == "README.md":
                specs.append(
                    DocSpec(
                        rel,
                        "design/_index.md",
                        30,
                        link_title="设计与页面",
                        extra_fm={
                            "icon": "fa-solid fa-palette",
                            "sidebar_root_for": "self",
                            "outputs": design_outputs,
                            "cascade": {"type": "docs", "page_width": "wide", "search_boost": 0.9},
                        },
                    )
                )
            elif parts[0] == "ui-rules":
                if path.name == "README.md":
                    specs.append(
                        DocSpec(
                            rel,
                            "design/ui-rules/_index.md",
                            20,
                            link_title="三端 UI 规范",
                            extra_fm={"icon": "fa-solid fa-mobile-screen", "section_index": "list"},
                        )
                    )
                else:
                    slug = ascii_slug(path.stem, rel)
                    specs.append(DocSpec(rel, f"design/ui-rules/{slug}.md", 10))
            elif parts[0] == "specs":
                slug = ascii_slug(path.stem, rel)
                if path.stem.startswith("admin"):
                    specs.append(DocSpec(rel, f"design/specs/admin/{slug}.md", 10))
                else:
                    specs.append(DocSpec(rel, f"design/specs/app/{slug}.md", 10))
            elif parts[0] == "wireframes":
                if path.name == "README.md":
                    specs.append(
                        DocSpec(
                            rel,
                            "design/wireframes/_index.md",
                            40,
                            link_title="线框稿",
                            extra_fm={"icon": "fa-solid fa-object-group", "section_index": "list"},
                        )
                    )
                else:
                    slug = ascii_slug(path.stem, rel)
                    specs.append(DocSpec(rel, f"design/wireframes/{slug}.md", 10))
            elif parts[0] == "references":
                if path.name == "README.md":
                    specs.append(
                        DocSpec(
                            rel,
                            "design/references/_index.md",
                            50,
                            link_title="交互参考",
                            extra_fm={"icon": "fa-solid fa-bookmark", "section_index": "list"},
                        )
                    )
                else:
                    slug = ascii_slug(path.stem, rel)
                    specs.append(DocSpec(rel, f"design/references/{slug}.md", 10))
            else:
                if path.name == "README.md":
                    slug = ascii_slug("-".join(parts[:-1]), rel)
                elif rel == "design/brand/name.md":
                    slug = "brand-name"
                else:
                    slug = ascii_slug("-".join(parts[:-1] + [path.stem]), rel)
                priority_map = {
                    "design/brand/name.md": 5,
                    "design/colors/colors.md": 10,
                    "design/tokens/README.md": 20,
                    "design/logo/README.md": 30,
                    "design/app-icon/README.md": 40,
                }
                weight = priority_map.get(rel, 60)
                specs.append(DocSpec(rel, f"design/brand/{slug}.md", weight))

    return specs, sections, skipped_counts


# Matches Markdown links/images even when the link label contains backticks (`[见 \`身份\`](...)`)
MD_LINK_RE = re.compile(
    r"(!?\[(?:`[^`]*`|[^\]`])*\])\((<[^>\n]+>|[^)\s]+)"
    r"""(\s+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\([^)]*\)))?\s*\)""")
INLINE_TOKEN_RE = re.compile(MD_LINK_RE.pattern + r"|`[^`]+`")
# Matches bare repo `.md` paths (strict trailing boundary so `.md.old` is never matched)
BARE_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_/.-])"
    r"((?:docs|规划|design)/[A-Za-z0-9_\u4e00-\u9fff./-]+\.md|(?:0[0-9]|1[0-6])_[A-Za-z0-9_\u4e00-\u9fff-]+\.md)"
    r"(?![A-Za-z0-9_.-])"
)
EXACT_CODE_PATH_RE = re.compile(
    r"^`((?:docs|规划|design)/[A-Za-z0-9_\u4e00-\u9fff./-]+\.md|(?:0[0-9]|1[0-6])_[A-Za-z0-9_\u4e00-\u9fff-]+\.md)`$"
)


def make_inline_link_label(repo_path: str) -> str:
    if repo_path.startswith("docs/changes/"):
        stem = posixpath.basename(repo_path)[:-3]
        return re.sub(r"^(\d{4})(\d{2})(\d{2})-", r"\1-\2-\3 ", stem)
    if repo_path in PLAN_EXPLICIT:
        return PLAN_EXPLICIT[repo_path][2]
    stem = posixpath.basename(repo_path)
    if stem == "README.md":
        return posixpath.basename(posixpath.dirname(repo_path))
    return stem[:-3] if stem.endswith(".md") else stem


def resolve_repo_path(
    raw_path: str,
    source_dir: str,
    source_to_url: Dict[str, str],
) -> Tuple[Optional[str], Optional[str]]:
    """Resolve raw_path -> (canonical_repo_rel, url_if_in_site_or_github)."""
    candidates = [
        raw_path,
        posixpath.normpath(posixpath.join(source_dir, raw_path)),
        posixpath.normpath(posixpath.join("规划", raw_path)),
    ]
    for cand in candidates:
        if cand.startswith("../") or cand == "..":
            continue
        if cand in source_to_url:
            return cand, source_to_url[cand]
    # Fallback to GitHub blob for real repository files excluded in active mode (fixes P1-01)
    for cand in candidates:
        if cand.startswith("../") or cand == "..":
            continue
        disk_path = REPO_ROOT / cand
        if disk_path.is_file():
            quoted = urllib.parse.quote(cand, safe="/")
            return cand, f"{GITHUB_REPO_URL}/blob/{GITHUB_BRANCH}/{quoted}"
    return None, None


def rewrite_links_in_line(
    line: str,
    source_rel: str,
    source_to_url: Dict[str, str],
    referenced_assets: Optional[Set[str]] = None,
) -> str:
    r"""Safely rewrite Markdown links/images and standalone repo path references.

    Protects multi-token inline code spans (e.g. regex literals) from modification,
    supports inline code inside link labels (`[见 \`身份\`](...)`), and copies referenced
    local image assets to static/synced-assets/ for offline rendering.
    """
    source_dir = posixpath.dirname(source_rel)

    # Tokenize line sequentially into: existing Markdown links/images | inline code spans | plain text
    # Order matters: MD_LINK_RE matches `[label with \`code\`](url)` BEFORE standalone backtick spans!
    out: List[str] = []
    pos = 0

    for m in INLINE_TOKEN_RE.finditer(line):
        if m.start() > pos:
            plain = line[pos : m.start()]
            out.append(_rewrite_bare_paths(plain, source_dir, source_to_url))

        tok = m.group(0)
        if tok.startswith("`"):
            # Only auto-link if the ENTIRE code span is a single exact repo `.md` path
            m_exact = EXACT_CODE_PATH_RE.match(tok)
            if m_exact:
                resolved, url = resolve_repo_path(m_exact.group(1), source_dir, source_to_url)
                if resolved and url:
                    out.append(f"[{make_inline_link_label(resolved)}]({url})")
                else:
                    out.append(tok)
            else:
                # Preserve all other inline code literals untouched (fixes P1-04)
                out.append(tok)
        else:
            out.append(_rewrite_md_link_token(tok, source_dir, source_to_url, referenced_assets))
        pos = m.end()

    if pos < len(line):
        out.append(_rewrite_bare_paths(line[pos:], source_dir, source_to_url))

    return "".join(out)


def _rewrite_bare_paths(text: str, source_dir: str, source_to_url: Dict[str, str]) -> str:
    def _sub(m: re.Match[str]) -> str:
        resolved, url = resolve_repo_path(m.group(1), source_dir, source_to_url)
        if resolved and url:
            return f"[{make_inline_link_label(resolved)}]({url})"
        return m.group(0)

    return BARE_PATH_RE.sub(_sub, text)


def _rewrite_md_link_token(
    tok: str,
    source_dir: str,
    source_to_url: Dict[str, str],
    referenced_assets: Optional[Set[str]],
) -> str:
    m = MD_LINK_RE.fullmatch(tok)
    if not m:
        return tok
    label_part, raw_target, title = m.groups()
    target = raw_target.strip("<>")
    if target.startswith(("#", "/", "?")) or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target):
        return tok

    path_part = re.split(r"[?#]", target, maxsplit=1)[0]
    suffix = target[len(path_part):] + (title or "")
    if not path_part:
        return tok

    decoded_path = urllib.parse.unquote(path_part)
    resolved = posixpath.normpath(posixpath.join(source_dir, decoded_path))
    if resolved.startswith(("../", "/")) or resolved == "..":
        return tok

    if resolved in source_to_url:
        return f"{label_part}({source_to_url[resolved]}{suffix})"

    readme_candidate = posixpath.join(resolved, "README.md")
    if readme_candidate in source_to_url:
        return f"{label_part}({source_to_url[readme_candidate]}{suffix})"

    disk_path = REPO_ROOT / resolved
    if disk_path.exists():
        # Local image assets referenced via `![alt](...)` or `[...](...png/svg)` -> local offline static mirror
        if disk_path.is_file() and disk_path.suffix.lower() in IMAGE_EXTS:
            if referenced_assets is not None:
                referenced_assets.add(resolved)
            quoted = urllib.parse.quote(resolved, safe="/")
            return f"{label_part}(/synced-assets/{quoted}{suffix})"
        kind = "tree" if disk_path.is_dir() else "blob"
        quoted = urllib.parse.quote(resolved, safe="/")
        return f"{label_part}({GITHUB_REPO_URL}/{kind}/{GITHUB_BRANCH}/{quoted}{suffix})"

    return tok


# A middle dot is also common inside change subjects ("晚 · 负责人要求…").
# Only explicit scope, attribution and reading instructions may leave their date.
SCOPE_PREFIX = re.compile(
    r"(?:阶段与决策编号见|本文是|本文不|业务规则只引用|规则只引用|生效范围|"
    r"(?:合并自|来源|维护|依据|用途|状态列)\s*[:：]|依据\s*\[|先读\[总则\])"
)


def split_inline_chained_dates(line: str) -> Tuple[List[str], List[str]]:
    """Return dated changes and explicit scope notes, keeping ambiguous chains intact."""
    dates = [0]
    scope: Dict[int, int] = {}
    mixed = False
    depth = 0
    in_code = False
    i = 0
    while i < len(line):
        ch = line[i]
        i += 1
        if ch == "`":
            in_code = not in_code
        if in_code:
            continue
        if ch in "（(「『【“[":
            depth += 1
        elif ch in "）)」』】”]":
            depth = max(0, depth - 1)
        elif depth == 0 and (ch in "·。；;" or (ch in " \t" and i > 1 and line[i-2] in "）)")):
            start = i
            while start < len(line) and line[start].isspace():
                start += 1
            if DATE_HEAD_RE.match(line[start:start + 10]):
                dates.append(start)
                i = start + 10
            elif start < len(line):
                if dates[-1] in scope and ch in "·。；;" and not SCOPE_PREFIX.match(line, start):
                    # A subsequent unlabeled clause could still describe the revision.
                    return [], [line.strip()]
                if (ch == "·" and start > i and SCOPE_PREFIX.match(line, start)
                        and line[dates[-1] + 10:i-1].strip()):
                    scope.setdefault(dates[-1], start)
                elif ch == "。" and not line.startswith("同日", start):
                    mixed = True

    if mixed and len(dates) > 1:
        return [], [line.strip()]
    splits = sorted(dates + list(scope.values()))
    if len(splits) == 1:
        return [line.strip()], []

    dated_parts: List[str] = []
    scope_parts: List[str] = []
    for idx, start in enumerate(splits):
        end = splits[idx + 1] if idx + 1 < len(splits) else len(line)
        chunk = line[start:end].strip()
        chunk = re.sub(r"^[·；;]\s*", "", chunk)
        chunk = re.sub(r"\s*[·]\s*$", "", chunk)
        if not chunk:
            continue
        if DATE_HEAD_RE.match(chunk):
            dated_parts.append(chunk)
        else:
            scope_parts.append(chunk)
    return dated_parts, scope_parts


def format_revision_entry(entry: str) -> Tuple[str, str]:
    m = DATE_HEAD_RE.match(entry.strip())
    if not m:
        return ("0000-00-00", entry.strip())
    date_str = m.group(1)
    rest = m.group(2).strip()
    rest = re.sub(r"^[·•]\s*", "", rest)

    if not rest:
        return date_str, f"**`{date_str}`**"
    m_topic = re.match(r"^([^：:（(\[\n]{2,28})([：:（(].*)$", rest, re.S)
    if m_topic:
        topic = m_topic.group(1).strip()
        tail = m_topic.group(2)
        formatted = f"**`{date_str}`** · **{topic}**{tail}"
    else:
        formatted = f"**`{date_str}`** · {rest}"
    return (date_str, formatted)


def is_doc_intro_sentence(chunk: str) -> bool:
    clean = re.sub(r"^202\d-\d{2}-\d{2}(?:（[^）]*）)?\s*[·•]?\s*", "", chunk).strip()
    if not clean:
        return False
    intro_markers = (
        "本文",
        "本节",
        "对照对象",
        "覆盖 ",
        "全新设计",
        "合并自",
        "这些信息",
        "负责人指示",
        "补充资料",
        "同一对象",
    )
    return clean.startswith(intro_markers)


def extract_parenthetical_revisions(line: str) -> Optional[Tuple[str, List[str]]]:
    m = re.search(r"（(202\d-\d{2}-\d{2})", line)
    if not m:
        return None
    open_idx = m.start()
    depth = 0
    close_idx = -1
    for i in range(open_idx, len(line)):
        ch = line[i]
        if ch == "（":
            depth += 1
        elif ch == "）":
            depth -= 1
            if depth == 0:
                close_idx = i
                break
    if close_idx == -1 or (close_idx - open_idx) < 300:
        return None
    inner = line[open_idx + 1 : close_idx].strip()
    parts, notes = split_inline_chained_dates(inner)
    if len(parts) < 2:
        return None
    prefix = line[:open_idx].strip()
    suffix = line[close_idx + 1 :].strip()
    if suffix.startswith(("。", ".")):
        intro = (prefix + suffix).strip()
    else:
        intro = (prefix.rstrip("，,") + "。" + (" " + suffix if suffix else "")).strip()
    return "\n\n".join([intro, *notes]), parts


def _split_paragraph_blocks(lines: List[str]) -> List[List[str]]:
    """Split lines into blank-line-separated logical blocks."""
    blocks: List[List[str]] = []
    cur: List[str] = []
    for line in lines:
        if not line.strip():
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(line)
    if cur:
        blocks.append(cur)
    return blocks


def collapse_revision_block(block_lines: List[str], opts: SyncOptions) -> Optional[List[str]]:
    """Safely extract ONLY pure dated revision lines while preserving ALL non-dated prose/lists.

    Guarantees (fixes P0-01):
      - Non-dated paragraphs (e.g. status mapping notes, scope notes, bold headings, bullet lists)
        are NEVER merged into revision entries and NEVER dropped at any `max_revisions` setting.
      - Trailing non-dated scope clauses on chained date lines are separated and kept visible.
    """
    trailing_hr: List[str] = []
    work_lines = list(block_lines)
    while work_lines and (not work_lines[-1].strip() or work_lines[-1].strip() in ("---", "***")):
        line = work_lines.pop()
        if line.strip() in ("---", "***"):
            trailing_hr.append(line)
    trailing_hr.reverse()

    blocks = _split_paragraph_blocks(work_lines)
    if not blocks:
        return None

    # Special case: single-line intro with huge parenthetical dated history (e.g. 13_命名与编码对照.md)
    if len(blocks) == 1 and len(blocks[0]) == 1:
        extracted = extract_parenthetical_revisions(blocks[0][0].strip())
        if extracted is not None:
            intro, parts = extracted
            res = _render_revisions_layout([intro], parts, [], opts)
            if trailing_hr:
                res.extend(trailing_hr + [""])
            return res

    # Classify each paragraph block safely without ever swallowing non-dated content
    before_blocks: List[str] = []
    after_blocks: List[str] = []
    dated_entries: List[str] = []
    seen_first_dated = False

    for blk in blocks:
        first_stripped = blk[0].strip()

        # Structural Markdown elements (headings, tables, callouts, fences) stay untouched
        if first_stripped.startswith(("#", "|", "> [!", "```")):
            if seen_first_dated:
                after_blocks.append("\n".join(blk))
            else:
                before_blocks.append("\n".join(blk))
            continue

        if all(l.strip() in ("---", "***") for l in blk):
            continue

        # Check line-by-line inside a block ONLY when the block begins with a dated revision
        if DATE_HEAD_RE.match(first_stripped):
            for raw_line in blk:
                stripped = raw_line.strip()
                if DATE_HEAD_RE.match(stripped):
                    dated_chunks, scope_chunks = split_inline_chained_dates(stripped)
                    for idx, chunk in enumerate(dated_chunks):
                        if not seen_first_dated and idx == 0 and is_doc_intro_sentence(chunk):
                            # Keep the date even on a lead paragraph. It may include
                            # instructions issued at the time, followed by a correction.
                            before_blocks.append(chunk)
                            seen_first_dated = True
                        else:
                            seen_first_dated = True
                            dated_entries.append(chunk)
                    for sc in scope_chunks:
                        before_blocks.append(sc)
                else:
                    # Non-dated line inside a block (e.g., list item or note): keep visible, NEVER swallow!
                    after_blocks.append(raw_line)
        else:
            # Pure non-dated paragraph / bullet list / bold scope section: ALWAYS preserve verbatim!
            # Keep standalone status/intro paragraphs visible right before revisions if before_blocks is short,
            # or after the collapsed revision block to maintain natural reading flow.
            block_text = "\n".join(blk)
            if not seen_first_dated:
                before_blocks.append(block_text)
            else:
                after_blocks.append(block_text)

    dated_only = [e for e in dated_entries if DATE_HEAD_RE.match(e)]
    if len(dated_only) < 2:
        return None

    res = _render_revisions_layout(before_blocks, dated_only, after_blocks, opts)
    if trailing_hr:
        res.extend(trailing_hr + [""])
    return res


def _render_revisions_layout(
    before_blocks: List[str],
    entries: List[str],
    after_blocks: List[str],
    opts: SyncOptions,
) -> List[str]:
    parsed: List[Tuple[str, int, str]] = []
    for idx, entry in enumerate(entries):
        d_str, formatted = format_revision_entry(entry)
        parsed.append((d_str, idx, formatted))

    by_date_sorted = sorted(parsed, key=lambda item: (-int(item[0].replace("-", "")), item[1]))
    total_count = len(by_date_sorted)
    latest_date = by_date_sorted[0][0]
    earliest_date = min(x[0] for x in by_date_sorted if x[0] != "0000-00-00")

    out: List[str] = []
    for blk in before_blocks:
        if blk.strip():
            out.append(blk.strip())
            out.append("")

    if opts.include_archive or opts.max_revisions > 0:
        if not opts.include_archive and total_count > opts.max_revisions:
            kept = by_date_sorted[: opts.max_revisions]
            header = (
                f"> [!DETAILS] 近期修订（仅留最近 {len(kept)} 条，最新 {latest_date}；共 {total_count} 条完整历史见源文件）"
            )
        else:
            kept = by_date_sorted
            summary_range = f"{earliest_date} ～ {latest_date}" if earliest_date != latest_date else latest_date
            header = f"> [!DETAILS] 历史修订记录（共 {total_count} 条，{summary_range}，按最新倒序）"

        out.append(header)
        out.append(">")
        for _, _, formatted in kept:
            safe_line = formatted.replace("\n", " ")
            out.append(f"> - {safe_line}")
            out.append(">")
        if out[-1] == ">":
            out.pop()
        out.append("")

    for blk in after_blocks:
        if blk.strip():
            out.append(blk.strip())
            out.append("")

    return out


def fold_notes_appendix(lines: List[str], opts: SyncOptions) -> List[str]:
    """Fold the notes at the end of a planning file the way notes at its top are folded, so the page still
    shows the latest few and points at the source for the rest. Only a closing section of plain paragraphs is
    folded; anything else is left as written."""
    start = next((i for i in range(len(lines) - 1, -1, -1) if lines[i].rstrip() == NOTES_APPENDIX), None)
    if start is None:
        return lines
    fence = None
    for line in lines[:start]:
        stripped = line.lstrip()
        if fence:
            if closes_fence(stripped, fence):
                fence = None
        else:
            fence = fence_marker(stripped)
    zone = lines[start + 1:]
    if fence or any(line.startswith(("#", "    ", "\t")) or fence_marker(line.lstrip()) for line in zone):
        return lines
    folded = collapse_revision_block(zone, opts)
    if folded is None:
        return lines
    return lines[:start + 1] + [""] + folded


def improve_readability(body: str, opts: SyncOptions) -> str:
    lines = fold_notes_appendix(body.splitlines(), opts)

    # Revision summaries belong to the opening prose. Stop before any code, so blank lines,
    # dates and headings inside examples never participate in paragraph splitting or sorting.
    end = next((i for i, line in enumerate(lines) if line.startswith(("    ", "\t"))
                or fence_marker(line.lstrip())), len(lines))
    lines, rest = lines[:end], lines[end:]
    first_h2 = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
    if first_h2 > 0:
        replaced = collapse_revision_block(lines[:first_h2], opts)
        if replaced is not None:
            lines = replaced + lines[first_h2:]
            first_h2 = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))

    if first_h2 < len(lines):
        next_heading = next(
            (i for i in range(first_h2 + 1, len(lines)) if lines[i].startswith(("## ", "### "))),
            len(lines),
        )
        if next_heading > first_h2 + 1:
            zone = lines[first_h2 + 1 : next_heading]
            replaced_sub = collapse_revision_block(zone, opts)
            if replaced_sub is not None:
                lines = lines[: first_h2 + 1] + [""] + replaced_sub + lines[next_heading:]

    # Keep paragraph spacing after code examples, but never edit their contents.
    out: List[str] = []
    prev_was_dated = False
    fence = None
    for line in lines + rest:
        stripped = line.lstrip()
        if fence:
            if closes_fence(stripped, fence):
                fence = None
            out.append(line)
            continue
        fence = fence_marker(stripped)
        is_dated = bool(not line.startswith(("    ", "\t")) and DATE_HEAD_RE.match(stripped))
        if is_dated and prev_was_dated:
            out.append("")
        out.append(line)
        prev_was_dated = is_dated

    return "\n".join(out).rstrip() + "\n"


def transform_body(
    body: str,
    source_rel: str,
    source_to_url: Dict[str, str],
    opts: SyncOptions,
    referenced_assets: Optional[Set[str]] = None,
) -> str:
    out_lines: List[str] = []
    fence: Optional[str] = None
    for line in body.splitlines():
        stripped = line.lstrip()
        if fence is None:
            fence = fence_marker(stripped)
            if fence or stripped.startswith("<!--"):
                out_lines.append(line)          # code and comments are quoted text, not references
                continue
            out_lines.append(rewrite_links_in_line(line, source_rel, source_to_url, referenced_assets))
        else:
            if closes_fence(stripped, fence):
                fence = None
            out_lines.append(line)

    linked = "\n".join(out_lines).rstrip() + "\n"
    return improve_readability(linked, opts)


def check_table_column_mismatches(source_rel: str, raw_text: str, lint: object) -> List[str]:
    """Table rows with text in cells beyond the header's columns, which Hugo leaves out of the page (P1-08).

    The reading is check-devlog.py's (`lint`): tables are found the way it finds them for the hand-written pages,
    so a code block is no table and a table without outer pipes, in a quote or in a list item, is one.
    """
    page = lint.parse_page(source_rel, raw_text)
    return [f"{source_rel}:{number} 表格列数({cells})超出表头({columns})"
            for number, cells, columns in lint.dropped_cells(page.body())]


def check_swallowed_tags(source_rel: str, raw_text: str, lint: object) -> List[str]:
    """Angle-bracket text outside backticks that a browser reads as an HTML tag ("<platform>"), as sync notes.

    The reading is check-devlog.py's (`lint`), which applies the same rule to the hand-written pages.
    """
    page = lint.parse_page(source_rel, raw_text)
    return [f"{LOST_PREFIX}{source_rel}:{number} {message}" for number, message in lint.swallowed_tags(page.body())]


def render_front_matter(fm: Dict[str, object]) -> str:
    lines = ["---"]
    for key, val in fm.items():
        if val is None:
            continue
        if isinstance(val, bool):
            lines.append(f"{key}: {'true' if val else 'false'}")
        elif isinstance(val, (int, float)):
            lines.append(f"{key}: {val}")
        elif isinstance(val, str):
            lines.append(f"{key}: {yaml_str(val)}")
        elif isinstance(val, list):
            items = ", ".join(str(x) for x in val)
            lines.append(f"{key}: [{items}]")
        elif isinstance(val, dict):
            lines.append(f"{key}:")
            for sub_k, sub_v in val.items():
                if isinstance(sub_v, bool):
                    lines.append(f"  {sub_k}: {'true' if sub_v else 'false'}")
                elif isinstance(sub_v, str):
                    lines.append(f"  {sub_k}: {yaml_str(sub_v)}")
                else:
                    lines.append(f"  {sub_k}: {sub_v}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def format_mtime_iso(mtime: float) -> str:
    """Return timezone-aware ISO-8601 timestamp using the system's real local timezone (fixes P2-05)."""
    return dt.datetime.fromtimestamp(mtime, tz=dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def load_sibling(name: str, filename: str):
    """Import a sibling script whose file name is not a module name (sync-dev-lanes.py, check-devlog.py)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / filename)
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


# Set by git while it runs a hook; inherited, they would point every call at that repository.
GIT_LOCATION_ENV = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX",
)
WARN_PREFIX = "WARN: "          # a sync note that is a warning in its own right, not an over-wide table row
LOST_PREFIX = "LOST: "          # a sync note about source text the browser would read as an HTML tag and not show


def git_read(*args: str, timeout: int = 30) -> Optional[str]:
    """Run a read-only git command in the planning repository; None when it fails."""
    env = {key: value for key, value in os.environ.items() if key not in GIT_LOCATION_ENV}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    try:
        done = subprocess.run(["git", "-C", str(REPO_ROOT), "-c", "core.quotepath=off", *args],
                              capture_output=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def git_names(*args: str) -> Optional[Set[str]]:
    """File names printed by a git command that was given -z."""
    out = git_read(*args)
    return None if out is None else {name for name in out.split("\0") if name}


def remote_main() -> Optional[str]:
    """Use the same ancestry and verified-fetch rules as the board and the overview."""
    kb = load_sibling("kanban", "kanban.py")
    found = kb.Repo(REPO_ROOT).ref()
    return found[1] if found and found[0] != "HEAD" else None


@dataclass
class MirrorState:
    """Where the working tree the site mirrors stands against the planning repository's remote main."""

    remote: Optional[str] = None          # short sha of remote main; None when this machine has no such commit
    head: Optional[str] = None
    comparison_failed: bool = False
    remote_commit: Optional[str] = None
    native_on_remote: Optional[Set[str]] = None
    inputs: Optional[SyncInputs] = None
    ahead: int = 0
    behind: int = 0
    behind_titles: List[str] = field(default_factory=list)     # subjects of merged commits the checkout lacks
    on_remote: Set[str] = field(default_factory=set)           # mirrored sources that exist on remote main
    stale_assets: Set[str] = field(default_factory=set)
    stale: Set[str] = field(default_factory=set)               # ... remote main changed, and the local copy is not that version
    unmerged: Set[str] = field(default_factory=set)            # ... changed here, and the local copy is not remote main's
    removed: Set[str] = field(default_factory=set)             # sources remote main deleted or renamed; still here
    missing: List[str] = field(default_factory=list)           # .md sources remote main added or changed; not here
    local_only: Set[str] = field(default_factory=set)          # .md sources .gitignore keeps on this machine; never merged

    @property
    def known(self) -> bool:
        return self.remote is not None and not self.comparison_failed

    @property
    def needs_retry(self) -> bool:
        return self.comparison_failed or (self.known and self.native_on_remote is None)


def mirror_state() -> MirrorState:
    """Compare the working tree with remote main. Reads git only; an unreadable repository yields 'unknown'.

    Content decides, not history: after a squash merge the local commits still count as "ahead", but a
    page whose text equals remote main's is neither stale nor unmerged.
    """
    state = MirrorState(head=(git_read("rev-parse", "--short", "HEAD") or "").strip() or None)
    remote = remote_main()
    if not remote:
        return state
    state.remote_commit = remote
    counts = (git_read("rev-list", "--left-right", "--count", f"HEAD...{remote}") or "").split()
    listed = git_names("ls-tree", "-r", "-z", "--name-only", remote, "--", *MIRROR_DIRS)
    differing = git_names("diff", "--name-only", "-z", remote, "--", *MIRROR_DIRS)       # working tree against remote main
    if len(counts) != 2 or not all(item.isdigit() for item in counts) or listed is None or differing is None:
        state.comparison_failed = True
        return state
    state.remote, state.ahead, state.behind, state.on_remote = remote[:7], int(counts[0]), int(counts[1]), listed
    if state.behind:
        state.behind_titles = [line for line in (git_read("log", "--format=%s", f"HEAD..{remote}", "--") or "").split("\n") if line]
    here = lambda name: (REPO_ROOT / name).is_file()
    untracked = git_names("ls-files", "--others", "--exclude-standard", "-z", "--", *MIRROR_DIRS)
    ignored = git_names("ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", *MIRROR_DIRS)
    base = (git_read("merge-base", "HEAD", remote) or "").strip()
    if not base or untracked is None or ignored is None:
        state.comparison_failed = True
        return state
    differs = differing | untracked
    state.local_only = {name for name in ignored - listed if name.endswith(".md") and here(name)}
    at_base = git_names("ls-tree", "-r", "-z", "--name-only", base, "--", *MIRROR_DIRS)
    remote_moved = git_names("diff", "--name-only", "-z", base, remote, "--", *MIRROR_DIRS)
    local_moved = git_names("diff", "--name-only", "-z", base, "--", *MIRROR_DIRS)
    if at_base is None or remote_moved is None or local_moved is None:
        state.comparison_failed = True
        return state
    local_moved |= untracked
    state.stale = {name for name in remote_moved & listed & differs if here(name)}
    state.unmerged = {name for name in local_moved & differs if here(name)}
    state.removed = {name for name in at_base - listed if here(name)}
    # Only what remote main added or changed can be "missing"; a file deleted here on purpose is local work.
    state.missing = sorted(name for name in remote_moved & listed if name.endswith(".md") and not here(name))
    return state


def mirror_safe(text: str) -> str:
    """A commit subject as callout text: nothing in it may open a shortcode or raw HTML."""
    return text.replace("{{", "{ {").replace("<", "&lt;")


def mirror_page_note(source_rel: str, state: MirrorState) -> Tuple[str, Dict[str, object]]:
    """Callout and front matter for one mirrored page whose source is not what remote main holds.

    A page without a callout is the merged baseline. That only holds if "could not compare" is said
    too: someone who opens one page directly never sees the banner on the section index.
    """
    if not state.known:
        return ("> [!WARNING] 无法核对这一页是不是已合并的基线\n"
                "> 本机没有可核实的规划仓库远端 `main` 的提交，或 Git 比较失败。这一页读的是本机工作树，可能落后，也可能含未合并的内容；"
                "要当依据，先让本机拿到远端主干（联网后重新同步）。\n\n",
                {"source_unverified": True, "mirror_drift": "unknown"})
    if source_rel in state.removed:
        return ("> [!WARNING] 远端主干已经删除或改名了这一页\n"
                f"> 本机还留着旧文件，所以它仍出现在本站；已合并的基线里没有这个路径。先在规划仓库执行 `{PULL_ADVICE}` 再看。\n\n",
                {"unmerged_source": True, "mirror_drift": "removed"})
    if source_rel in state.local_only:      # kept out of the repository on purpose: "not merged yet" would promise a merge
        return ("> [!NOTE] 本机专有资料，不进远端主干\n"
                "> 这一页的源文件被 `.gitignore` 排除：只留在这台机器上，不随提交公开，也不是已合并的基线。\n\n",
                {"unmerged_source": True, "mirror_drift": "local_only"})
    if source_rel not in state.on_remote:
        return ("> [!WARNING] 源文件还没有合入远端主干\n"
                "> 这一页只存在于本机的工作树，不是已合并的基线；合入之前不要当作现行依据。\n\n",
                {"unmerged_source": True, "mirror_drift": "unmerged"})
    stale, unmerged = source_rel in state.stale, source_rel in state.unmerged
    if not stale and not unmerged:
        return "", {}
    parts = (["远端主干上有这一页更新的版本，本机还没有拿到"] if stale else []) \
        + (["本机的这一页含有还没合入远端主干的改动"] if unmerged else [])
    advice = f"先在规划仓库执行 `{PULL_ADVICE}` 再看。" if stale else "合入之前，新增的部分不算已确认的基线。"
    return ("> [!WARNING] 本页与远端主干不一致\n> " + "；".join(parts) + "。已合并的基线以远端主干为准，" + advice + "\n\n",
            {"mirror_drift": "stale" if stale and not unmerged else "unmerged" if unmerged and not stale else "both"})


def mirror_section_note(section: str, state: MirrorState) -> str:
    """Banner for a section index when the checkout it mirrors lags remote main."""
    if not state.known:
        return ("> [!WARNING] 无法核对远端主干\n"
                "> 本机没有可核实的规划仓库远端 `main` 的提交，或 Git 比较失败。本分区读的是本机工作树，可能落后，也可能含未合并内容。\n\n")
    prefix = SECTION_SOURCE[section] + "/"
    missing = [name for name in state.missing if name.startswith(prefix)]
    stale = sorted(name for name in state.stale if name.startswith(prefix))
    assets = sum(name.startswith(prefix) for name in state.stale_assets)
    if not state.behind:                # ahead, or level: nothing merged is absent, whatever was deleted here
        return ""
    lines = [f"> [!WARNING] 本站镜像落后远端主干 {state.behind} 个提交",
             f"> 本分区读的是本机工作树（`{state.head}`），远端主干已到 `{state.remote}`。已合并、本机还没有的提交："]
    lines += [f"> - {mirror_safe(title)}" for title in state.behind_titles[:8]]
    if len(state.behind_titles) > 8:
        lines.append(f"> - 另有 {len(state.behind_titles) - 8} 个提交未列出")
    lines.append("> ")
    if missing:
        lines.append(f"> 本分区因此缺 {len(missing)} 份已合并的文件：" + "、".join(f"`{Path(name).name}`" for name in missing[:6])
                     + ("等" if len(missing) > 6 else "") + "。")
    if assets:
        lines.append(f"> 本分区有 {assets} 份素材与远端版本不同，含本次未引用的素材。")
    if stale:
        lines.append(f"> 本分区另有 {len(stale)} 页是旧文字，各页页首有提示。")
    lines.append(f"> 处理：在规划仓库执行 `{PULL_ADVICE}`，文档站会自动重新同步；现状见 [开发线总览](/devlog/lanes/#baseline)。")
    return "\n".join(lines) + "\n\n"


def source_digest(text: str) -> str:
    """Let an independent lanes refresh verify the source of an existing mirror."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_target_files(opts: SyncOptions) -> Tuple[Dict[str, str], Set[str], List[str], Dict[str, int]]:
    specs, synthetic_sections, skipped_counts = collect_doc_specs(opts)
    state = mirror_state()
    selected = {spec.source_rel for spec in specs}
    state = replace(state, stale=state.stale & selected, unmerged=state.unmerged & selected,
                    local_only=state.local_only & selected,
                    stale_assets={path for path in state.stale if Path(path).suffix.lower() in IMAGE_EXTS})
    collisions: List[str] = []
    notes: List[str] = []
    for name in sorted(PINNED_ACTIVE_CHANGES):
        if not (REPO_ROOT / name).is_file():
            notes.append(f"{WARN_PREFIX}置顶名单里的变更记录不存在：{name}（改了名就更新 PINNED_ACTIVE_CHANGES）")

    seen_targets: Dict[str, str] = {}
    source_to_url: Dict[str, str] = {}
    for spec in specs:
        if spec.target_rel in seen_targets:
            collisions.append(
                f"Target collision: {spec.target_rel} <- {seen_targets[spec.target_rel]} and {spec.source_rel}"
            )
        seen_targets[spec.target_rel] = spec.source_rel
        source_to_url[spec.source_rel] = target_to_url(spec.target_rel)

    # Hard-fail before generating or modifying any files (fixes P0-05)
    if collisions:
        raise SyncCollisionError("\n".join(collisions))

    git_lastmod = extract_git_lastmod()
    if specs and not git_lastmod:
        notes.append(f"{WARN_PREFIX}没有读到 Git 提交日期，各页的更新日期改用了文件修改时间")
    rendered: Dict[str, str] = {}
    referenced_assets: Set[str] = set()
    try:
        lint = load_sibling("check_devlog", "check-devlog.py")
    except Exception as exc:        # the mirror still syncs; a check that could not run is said out loud
        lint = None
        notes.append(f"{WARN_PREFIX}没能检查源文件里会被浏览器当成 HTML 标签的文字，也没能检查表格里多出表头、页面上不显示的格子（check-devlog.py 载入失败：{type(exc).__name__}）")

    for target_rel, meta in synthetic_sections.items():
        if target_rel in seen_targets:
            continue
        fm = {k: v for k, v in meta.items() if k != "intro"}
        intro = str(meta.get("intro", ""))
        section = target_rel.split("/")[0]
        banner = mirror_section_note(section, state) if target_rel == f"{section}/_index.md" and section in SECTION_SOURCE else ""
        rendered[target_rel] = render_front_matter(fm) + banner + intro

    for spec in specs:
        src_path = REPO_ROOT / spec.source_rel
        raw = src_path.read_text(encoding="utf-8")
        if lint is not None:
            notes.extend(check_table_column_mismatches(spec.source_rel, raw, lint))
            notes.extend(check_swallowed_tags(spec.source_rel, raw, lint))
        title, raw_body = extract_title_and_body(raw, fallback_title=src_path.stem)
        body = transform_body(raw_body, spec.source_rel, source_to_url, opts, referenced_assets)
        link_title = spec.link_title or make_short_link_title(src_path.stem, title, spec.date)
        description = extract_description(body, fallback=title)
        if lint is not None and description != title and lint.swallowed_tags([(1, description)]):
            # The source reads right and its first paragraph does not survive being cut down to one line (a code
            # span cut open, a tag left without its end): the title is a summary that loses nothing.
            notes.append(f"{WARN_PREFIX}{spec.source_rel} 的摘要里有会被浏览器当成 HTML 标签的文字，改用标题作摘要：{description}")
            description = title

        lastmod = git_lastmod.get(spec.source_rel)
        if not lastmod:
            lastmod = format_mtime_iso(src_path.stat().st_mtime)

        fm: Dict[str, object] = {
            "title": title,
            "linkTitle": link_title,
            "description": description,
            "weight": spec.weight,
            "lastmod": lastmod,
            "source_path": spec.source_rel,
            "source_sha256": source_digest(raw),
        }
        if spec.date:
            fm["date"] = spec.date
        fm.update(spec.extra_fm)
        drift_note, drift_fm = mirror_page_note(spec.source_rel, state)
        fm.update(drift_fm)

        # Render source bar via dual-output shortcode (HTML bar / pure Markdown note, fixes P1-03)
        rendered[spec.target_rel] = render_front_matter(fm) + "{{< source-bar >}}\n\n" + drift_note + body

    # design/_index.md comes from design/README.md, so the section banner has to be added to a real page
    for section in SECTION_SOURCE:
        index = f"{section}/_index.md"
        banner = mirror_section_note(section, state)
        if banner and index in seen_targets:
            head, sep, rest = rendered[index].partition("{{< source-bar >}}\n\n")
            rendered[index] = head + sep + banner + rest if sep else rendered[index]

    LAST_MIRROR_STATE[0] = state
    return rendered, referenced_assets, notes, skipped_counts


LAST_MIRROR_STATE: List[Optional[MirrorState]] = [None]     # what the latest build_target_files() saw


def native_paths() -> Iterator[Path]:
    """Only hand-written pages. Generated pages must never trigger their own watcher."""
    if not CONTENT_DIR.is_dir():
        return
    for child in CONTENT_DIR.iterdir():
        if child.name in MANAGED_SECTIONS:
            continue
        for path in child.rglob("*.md") if child.is_dir() else (child,):
            if (path.suffix == ".md" and not path.name.startswith(".tmp-")
                    and path not in (LANES_PAGE, LANES_PAGE.with_name("now.md")) and path.is_file()):
                yield path


def cited_by_dated_pages() -> Set[str]:
    """Addresses of the change records that dated hand-written pages link to."""
    cited: Set[str] = set()
    for path in native_paths():
        if parse_date_prefix(path.stem):
            with contextlib.suppress(OSError, UnicodeError):
                cited.update(f"/{found.lower().removesuffix('.md')}/" for found in CHANGE_LINK.findall(path.read_text(encoding="utf-8")))
    return cited


def native_unmerged(state: MirrorState) -> Optional[List[str]]:
    """Compare against the exact commit used for the mirror, even if a fetch has since finished."""
    if not state.known:
        return None
    listed = git_names("ls-tree", "-r", "-z", "--name-only", state.remote_commit or state.remote, "--", "site/content")
    if listed is None:
        state.native_on_remote = None
        return None
    local = {path.relative_to(CONTENT_DIR).as_posix() for path in native_paths()}
    state.native_on_remote = {name for name in local if f"site/content/{name}" in listed}
    return sorted(local - state.native_on_remote)


def write_mirror_data(state: MirrorState, opts: SyncOptions = SyncOptions(), check_only: bool = False) -> bool:
    """Compare the menu's positive path list even in read-only checks."""
    pages = native_unmerged(state)
    if check_only:
        # --check has no --serve flag. Check a preview's mirror without changing its draft-link setting.
        current = published_options()
        if current is not None:
            opts = replace(opts, lanes=current.lanes)
    data = {"remote": state.remote if pages is not None else None, "native_unmerged": pages or [],
            "native_on_remote": sorted(state.native_on_remote or ()), "profile": sync_profile(opts)}
    content = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    with contextlib.suppress(OSError, UnicodeError):
        if MIRROR_DATA.read_text(encoding="utf-8") == content:
            return False
    if not check_only:
        atomic_write_text(MIRROR_DATA, content)
    return True


def sync_referenced_assets(referenced_assets: Set[str], check_only: bool = False) -> Tuple[int, int]:
    """Copy referenced local images into site/static/synced-assets/ for offline preview."""
    updated = 0
    removed = 0
    expected: Set[Path] = set()

    for rel in sorted(referenced_assets):
        src = REPO_ROOT / rel
        if not src.is_file():
            continue
        dest = SYNCED_ASSETS_DIR / rel
        expected.add(dest)
        src_bytes = src.read_bytes()
        if dest.exists() and dest.read_bytes() == src_bytes:
            continue
        updated += 1
        if not check_only:
            dest.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=str(dest.parent))
            try:
                with os.fdopen(fd, "wb") as fh:
                    fh.write(src_bytes)
                keep_file_mode(tmp_name, dest)
                os.replace(tmp_name, dest)
            except Exception:
                with contextlib.suppress(OSError):
                    os.unlink(tmp_name)
                raise

    if SYNCED_ASSETS_DIR.is_dir():
        for existing in sorted(SYNCED_ASSETS_DIR.rglob("*")):
            if existing.is_file() and existing not in expected:
                removed += 1
                if not check_only:
                    existing.unlink()
        if not check_only:
            for sub in sorted(SYNCED_ASSETS_DIR.rglob("*"), reverse=True):
                if sub.is_dir() and not any(sub.iterdir()):
                    sub.rmdir()

    return updated, removed


LAST_PUBLISHED: Optional[MirrorState] = None   # a check or a failed sync cannot advance the watcher


def apply_sync(
    opts: SyncOptions,
    check_only: bool = False,
    _already_locked: bool = False,
) -> Tuple[int, int, int, List[str], Dict[str, int]]:
    global LAST_PUBLISHED
    ctx = contextlib.nullcontext() if _already_locked else sync_process_lock(read_only=check_only)
    with ctx:
        # A save between the Git comparison and reading the body must not publish new text with
        # an old drift notice. Retry boundedly. The watcher also checks for edits during the writes.
        for _ in range(3):
            inputs = current_inputs()
            rendered, referenced_assets, notes, skipped_counts = build_target_files(opts)
            if inputs == current_inputs():
                break
        else:
            raise SyncCollisionError("同步期间源文件或 Git 版本持续变化，请稍后重试。")
        written = 0
        unchanged = 0
        removed = 0

        expected_paths = {CONTENT_DIR / rel for rel in rendered.keys()}

        for rel, content in sorted(rendered.items()):
            dest = CONTENT_DIR / rel
            if dest.exists() and dest.read_text(encoding="utf-8") == content:
                unchanged += 1
                continue
            written += 1
            if not check_only:
                atomic_write_text(dest, content)

        for section in MANAGED_SECTIONS:
            sec_dir = CONTENT_DIR / section
            if not sec_dir.is_dir():
                continue
            for existing in sorted(sec_dir.rglob("*.md")):
                if existing not in expected_paths:
                    removed += 1
                    if not check_only:
                        existing.unlink()
            if not check_only:
                for sub in sorted(sec_dir.rglob("*"), reverse=True):
                    if sub.is_dir() and not any(sub.iterdir()):
                        sub.rmdir()

        asset_updated, asset_removed = sync_referenced_assets(referenced_assets, check_only=check_only)
        written += asset_updated
        removed += asset_removed
        state = LAST_MIRROR_STATE[0]
        if state is not None:
            if write_mirror_data(state, opts, check_only):
                written += 1
            if not check_only:
                state.inputs = inputs
                LAST_PUBLISHED = state

        return written, unchanged, removed, notes, skipped_counts


def find_hugo() -> str:
    env_path = os.environ.get("PATH", "")
    search_path = f"/opt/homebrew/bin:/usr/local/bin:{env_path}"
    hugo_bin = shutil.which("hugo", path=search_path)
    if not hugo_bin:
        raise RuntimeError("未找到 hugo，请先运行 brew install hugo 或检查 PATH。")
    return hugo_bin


def build_env() -> Dict[str, str]:
    # Hugo runs git as well (enableGitInfo), so it must not inherit the repository a hook points at.
    env = {key: value for key, value in os.environ.items() if key not in GIT_LOCATION_ENV}
    path = env.get("PATH", "")
    for extra in ("/opt/homebrew/bin", "/usr/local/bin"):
        if extra not in path.split(":"):
            path = f"{extra}:{path}"
    env["PATH"] = path
    env["GOWORK"] = "off"
    env["HUGO_MODULE_WORKSPACE"] = "off"
    env.pop("HUGO_MODULE_REPLACEMENTS", None)
    return env


def run_build() -> int:
    hugo = find_hugo()
    cmd = [
        hugo,
        "-s",
        str(SITE_DIR),
        "--cleanDestinationDir",
        "--gc",
        "--minify",
        "--environment",
        "production",
        "--printPathWarnings",
    ]
    print(f"[oink] Running production build: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=REPO_ROOT, env=build_env())
    return proc.returncode


def snapshot_source_mtimes() -> Dict[str, int]:
    """Modification times of everything a sync reads: the Markdown sources and the images they embed."""
    watched = {".md", *IMAGE_EXTS}
    snap: Dict[str, int] = {}
    for folder in MIRROR_DIRS:
        root = REPO_ROOT / folder
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in watched or ("_archive" in path.parts and path.suffix.lower() == ".md"):
                continue
            try:
                snap[path.as_posix()] = path.stat().st_mtime_ns
            except OSError:
                pass
    # Hugo watches hand-written bodies itself. Only a change to their names affects the mirror menu,
    # and only the change records that dated pages link to affect which records stay.
    for path in native_paths():
        snap[path.as_posix()] = 0
    for url in cited_by_dated_pages():
        snap[url] = 0
    return snap


@dataclass(frozen=True)
class SyncInputs:
    files: Dict[str, int]
    refs: Tuple[Optional[str], Optional[str]]


def current_inputs() -> SyncInputs:
    return SyncInputs(snapshot_source_mtimes(), mirror_refs())


def mirror_refs() -> Tuple[Optional[str], Optional[str]]:
    """(HEAD, remote main): when either moves, the drift notes on the generated pages are out of date."""
    return ((git_read("rev-parse", "HEAD") or "").strip() or None, remote_main())


def refresh_lanes(fetch: bool, quiet: bool = False, opts: Optional[SyncOptions] = None,
                  prefetched_board=None, _already_locked: bool = False) -> bool:
    """Regenerate the dev-lane overview; a failure costs that page, never the docs sync."""
    try:
        lanes = load_sibling("sync_dev_lanes", "sync-dev-lanes.py")
        changed, data = lanes.refresh(fetch=fetch, sync_options=opts, prefetched_board=prefetched_board,
                                      _already_locked=_already_locked)
    except Exception as exc:
        print(f"[oink] WARN: 开发线总览没有生成（{type(exc).__name__}: {exc}）", file=sys.stderr, flush=True)
        return False
    if changed or not quiet:
        print(f"[oink] LANES: {'updated' if changed else 'unchanged'} devlog/lanes.md "
              f"（{lanes.count_summary(data)}）", flush=True)
    return True


def lanes_loop(opts: SyncOptions, stop_event: threading.Event) -> None:
    """Keep the dev-lane overview fresh under --serve.

    A thread of its own, and a daemon: a fetch or a gh call that hangs on the network must neither
    hold back the re-sync of edited sources nor keep the process alive after Hugo has exited.
    """
    last_fetch = time.monotonic()
    while not stop_event.wait(LANES_REFRESH_SECONDS):
        fetch = opts.fetch and time.monotonic() - last_fetch >= LANES_FETCH_SECONDS
        refresh_lanes(fetch=fetch, quiet=True, opts=opts)
        if fetch:
            last_fetch = time.monotonic()


def watch_sources_loop(opts: SyncOptions, stop_event: threading.Event, interval: float = 1.0) -> None:
    """Watch source files; advance snapshot ONLY after a successful sync and backoff on error (fixes P1-07).

    Also re-syncs when HEAD or remote main moves: the drift notes on the generated pages depend on
    both, and neither shows up as a changed source file. Only local refs are read here; the fetch that
    moves remote main happens in lanes_loop().
    """
    published = LAST_PUBLISHED
    prev = published.inputs if published and published.inputs else current_inputs()
    refs = prev.refs
    last_refs = time.monotonic()
    consecutive_errors = 0
    restore_lanes = False

    def different_profile() -> bool:
        profile = published_options()
        return profile is None or sync_profile(profile) != sync_profile(opts)

    while not stop_event.wait(interval if consecutive_errors == 0 else min(10.0, interval * (2**consecutive_errors))):
        now = time.monotonic()
        if now - last_refs >= REFS_POLL_SECONDS:
            last_refs = now
            refs = mirror_refs()
        curr = SyncInputs(snapshot_source_mtimes(), refs)
        # A production build or another one-shot sync may have replaced the shared Hugo inputs.
        retry = published and published.needs_retry
        if curr != prev or consecutive_errors or retry or restore_lanes or (published and different_profile()):
            try:
                with sync_process_lock():
                    # Another build may publish while this editor is waiting for the lock.
                    if published and not restore_lanes and different_profile():
                        print("[oink-watch] 站点生成模式已变化，正在恢复本次预览范围。", file=sys.stderr, flush=True)
                        restore_lanes = True
                    written, _, removed, _, _ = apply_sync(opts, _already_locked=True)
                    if restore_lanes and opts.lanes and not refresh_lanes(fetch=False, opts=opts, _already_locked=True):
                        raise RuntimeError("恢复预览范围时未能更新总览")
                restore_lanes = False
                published = LAST_PUBLISHED
                prev = published.inputs if published and published.inputs else curr
                refs = prev.refs
                if published and published.needs_retry:
                    raise RuntimeError("暂时无法核实远端目录，相关菜单已隐藏")
                consecutive_errors = 0
                if written or removed:
                    print(
                        f"[oink-watch] Re-synced source changes (updated={written}, removed={removed})",
                        flush=True,
                    )
            except Exception as exc:
                consecutive_errors = min(consecutive_errors + 1, 4)
                print(
                    f"[oink-watch] Sync error (will retry): {exc}",
                    file=sys.stderr,
                    flush=True,
                )


def hugo_serve_command(hugo: str, bind: str, port: int, live_reload: bool = False) -> List[str]:
    """Command line of the preview server.

    Live reload is off unless asked for: Hugo answers every rebuild by refreshing every open page, and
    the dev-lane overview is regenerated about once a minute, so a page being read would keep reloading.
    Without it Hugo still serves the newest content; the reader refreshes to see it.
    """
    cmd = [
        hugo,
        "serve",
        "-s",
        str(SITE_DIR),
        "-D",
        "--renderToMemory",
        "--bind",
        bind,
        "--port",
        str(port),
        "--baseURL",
        f"http://{bind}:{port}/",
        "--appendPort=false",
        "--printPathWarnings",
    ]
    return cmd if live_reload else cmd + ["--disableLiveReload"]


def run_serve(opts: SyncOptions, bind: str, port: int) -> int:
    hugo = find_hugo()
    stop_event = threading.Event()
    watcher = threading.Thread(target=watch_sources_loop, args=(opts, stop_event), daemon=False)
    base_url = f"http://{bind}:{port}/"
    cmd = hugo_serve_command(hugo, bind, port, opts.live_reload)
    print(f"[oink] Watching 规划/, docs/, design/ and starting Hugo on {base_url}"
          + ("" if opts.live_reload else " (open pages are not refreshed automatically; pass --live-reload to turn that on)"))
    proc: Optional[subprocess.Popen] = None

    def _handle_sig(signum: int, _frame: object) -> None:
        stop_event.set()
        if proc is not None and proc.poll() is None:
            proc.terminate()

    # Hugo first: if it cannot be started, no watcher is left running to keep this process alive.
    # Whatever happens after that, the finally below stops the watcher and Hugo together.
    try:
        proc = subprocess.Popen(cmd, cwd=REPO_ROOT, env=build_env())
        signal.signal(signal.SIGINT, _handle_sig)
        signal.signal(signal.SIGTERM, _handle_sig)
        watcher.start()
        if opts.lanes:
            threading.Thread(target=lanes_loop, args=(opts, stop_event), daemon=True).start()
        return proc.wait()
    finally:
        stop_event.set()
        if proc is not None and proc.poll() is None:
            proc.terminate()
            with contextlib.suppress(subprocess.TimeoutExpired):
                proc.wait(timeout=5)
        if watcher.is_alive():
            watcher.join(timeout=10)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Couli docs into the OINK Hugo site.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--check", action="store_true",
                            help="Check that synced files, the dev-lane overview and hand-written pages are in order. Writes no "
                                 "site file; unless --no-fetch is given it fetches remote main into a private ref inside .git.")
    mode_group.add_argument("--build", action="store_true", help="Sync and run a production Hugo build into site/public/.")
    mode_group.add_argument("--serve", action="store_true", help="Sync, watch source dirs, and run hugo serve in memory.")
    parser.add_argument(
        "--include-archive",
        action="store_true",
        help="Include all historical changes, old research, proposals, wireframes, and full revision logs.",
    )
    parser.add_argument(
        "--changes-days",
        type=int,
        default=14,
        help="Keep docs/changes/ within N days of the latest change in default mode (default: 14); "
             "pinned records and those dated pages link to stay whatever their age.",
    )
    parser.add_argument(
        "--max-revisions",
        type=int,
        default=3,
        help="Keep at most N latest revision log items per doc in default mode (default: 3; 0 strips all).",
    )
    parser.add_argument("--bind", default="127.0.0.1", help="Bind address for --serve (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=1313, help="Port for --serve (default: 1313).")
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="Do not contact the remotes; compare the checkout with the remote-main commits this machine already has.",
    )
    parser.add_argument(
        "--live-reload",
        action="store_true",
        help="With --serve: let Hugo refresh every open page on each rebuild. Off by default, because the "
             "dev-lane overview is regenerated about once a minute and each rebuild would reload the page being read.",
    )
    args = parser.parse_args()
    with contextlib.suppress(AttributeError, ValueError):
        sys.stdout.reconfigure(line_buffering=True)     # keep [oink] lines in order with Hugo's when logged to a file

    opts = SyncOptions(
        include_archive=args.include_archive,
        changes_days=max(1, args.changes_days),
        max_revisions=max(0, args.max_revisions),
        lanes=args.serve,
        fetch=not args.no_fetch,
        live_reload=args.live_reload,
    )

    if not args.serve:
        return publish(opts, args)
    try:
        with preview_profile(opts):
            return publish(opts, args)
    except SyncCollisionError as exc:
        print(f"[oink] ERROR: {exc}", file=sys.stderr)
        return 1


def publish(opts: SyncOptions, args: argparse.Namespace) -> int:
    # Fetch once before computing drift. Only publish the overview once the exact
    # pages it links to have been written and any obsolete sections removed.
    fetched = lanes_ok = True
    board = None
    if opts.fetch:
        if args.check:
            fetched = fetch_remote_main()
        else:
            try:
                board = load_sibling("sync_dev_lanes", "sync-dev-lanes.py").prefetch_sources()
            except Exception as exc:
                print(f"[oink] WARN: 开发线数据源未能刷新（{type(exc).__name__}: {exc}）", file=sys.stderr)
                lanes_ok = False

    try:
        if args.check:
            written, unchanged, removed, notes, skipped = apply_sync(opts, check_only=True)
        else:
            with sync_process_lock():
                written, unchanged, removed, notes, skipped = apply_sync(opts, _already_locked=True)
                if lanes_ok:
                    lanes_ok = refresh_lanes(fetch=opts.fetch, opts=opts, prefetched_board=board, _already_locked=True)
                if args.build:
                    if not lanes_ok:
                        print("[oink] ERROR: 开发线总览没有生成，正式构建不继续。", file=sys.stderr)
                        return 1
                    _print_sync_summary("SYNC", opts, written, unchanged, removed, skipped, notes, show_notes=True)
                    return run_build()
    except SyncCollisionError as exc:
        print(f"[oink] ERROR: {exc}", file=sys.stderr)
        return 1

    mode = "CHECK" if args.check else "SYNC"
    dropped_cells = _print_sync_summary(mode, opts, written, unchanged, removed, skipped, notes, show_notes=True)

    if args.check:
        failed = False
        if written > 0 or removed > 0:
            print("[oink] Check failed: run `python3 scripts/sync-oink-docs.py` to refresh.", file=sys.stderr)
            failed = True
        state = LAST_MIRROR_STATE[0]
        if state is None or not state.known:
            print("[oink] Check failed: the mirror cannot be compared with remote main "
                  "(this checkout has no remote-main commit, or git could not read it).", file=sys.stderr)
            failed = True
        elif state.remote_commit and state.native_on_remote is None:
            print("[oink] Check failed: cannot verify hand-written page paths on remote main.", file=sys.stderr)
            failed = True
        elif state.behind:
            print(f"[oink] Check failed: the mirror is {state.behind} commit(s) behind remote main — "
                  f"merge it into this checkout (`{PULL_ADVICE}`).", file=sys.stderr)
            failed = True
        elif not fetched:
            print(f"[oink] NOTE: remote main could not be fetched; compared with the commit this machine has ({state.remote}).")
        if dropped_cells:
            print(f"[oink] Check failed: {dropped_cells} place(s) in the source files lose text when rendered (see the WARN "
                  "lines above) — for a table row, escape the extra `|` or widen the header; for text in angle brackets, "
                  "put it in backticks.", file=sys.stderr)
            failed = True
        if not LANES_PAGE.is_file():
            print("[oink] Check failed: the dev-lane overview (site/content/devlog/lanes.md) is missing, so every link to "
                  "/devlog/lanes/ is broken — run `python3 scripts/sync-oink-docs.py` to generate it.", file=sys.stderr)
            failed = True
        if lint_pages(opts):
            print("[oink] Check failed: hand-written pages have errors (see [devlog] lines above).", file=sys.stderr)
            failed = True
        if adr_index_problems():
            print("[oink] Check failed: the ADR index (docs/adr/README.md) does not match the ADR headers, or a header "
                  "is wrong (see the ERROR lines above) — run `python3 scripts/adr-index.py`.", file=sys.stderr)
            failed = True
        return 1 if failed else 0

    if args.serve:
        if not lanes_ok and not LANES_PAGE.is_file():
            print("[oink] WARN: 开发线总览还没有生成，/devlog/lanes/ 暂时打不开；预览期间约每分钟重试一次。", file=sys.stderr)
        return run_serve(opts, args.bind, args.port)

    if not lanes_ok:            # the mirror is synced, but the run did not do all it is for
        print("[oink] ERROR: 镜像已同步，但开发线总览没有生成（原因见上面的 WARN）。", file=sys.stderr)
        return 1
    return 0


def fetch_remote_main() -> bool:
    """Ask the planning remote for its main. Only the board's private ref moves; no branch or file is touched."""
    try:
        lanes = load_sibling("sync_dev_lanes", "sync-dev-lanes.py")
        if lanes.load_script("kanban", "kanban.py").Repo(REPO_ROOT).fetch():
            return True
        print("[oink] WARN: 没有拉到远端主干（网络或凭据），按本机已有的提交比较", file=sys.stderr)
    except Exception as exc:
        print(f"[oink] WARN: 没有拉到远端主干（{type(exc).__name__}: {exc}），按本机已有的提交比较", file=sys.stderr)
    return False


def adr_index_problems() -> int:
    """Run scripts/adr-index.py --check: a bad ADR header, or an index that was not regenerated. Nothing is written."""
    if not (SCRIPTS_DIR / "adr-index.py").is_file():
        return 0
    try:
        return int(load_sibling("adr_index", "adr-index.py").main(["--check"]))
    except Exception as exc:        # a check that could not run has not passed
        print(f"[oink] ERROR: ADR 索引没有检查成（{type(exc).__name__}: {exc}）", file=sys.stderr)
        return 1


def lint_pages(opts: SyncOptions) -> int:
    """Run scripts/check-devlog.py over the hand-written pages; returns the number of errors."""
    try:
        lint = load_sibling("check_devlog", "check-devlog.py")
        found = lint.run(facts=lint.gather_facts(sync_options=opts))
    except Exception as exc:        # a check that could not run has not passed
        print(f"[oink] ERROR: 手写页面没有检查成（{type(exc).__name__}: {exc}）", file=sys.stderr)
        return 1
    for line in lint.report(found):
        print(line)
    return sum(item.level == "ERROR" for item in found)


def _print_sync_summary(
    mode: str,
    opts: SyncOptions,
    written: int,
    unchanged: int,
    removed: int,
    skipped: Dict[str, int],
    notes: List[str],
    show_notes: bool,
) -> int:
    """Print what the sync did and what it noticed; returns the number of places where source text is lost when
    rendered (table rows with more cells than the header, angle-bracket text read as an HTML tag)."""
    total = written + unchanged
    profile = "ARCHIVE" if opts.include_archive else f"ACTIVE(changes<={opts.changes_days}d,rev<={opts.max_revisions})"
    skipped_total = sum(skipped.values())
    print(
        f"[oink] {mode} [{profile}]: total={total} updated={written} unchanged={unchanged} "
        f"removed={removed} filtered_out={skipped_total}"
    )
    if skipped:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(skipped.items()))
        print(f"[oink] Filtered noise: {detail}")
    state = LAST_MIRROR_STATE[0]
    if state is None or not state.known:
        print("[oink] BASE: remote main is unavailable or could not be compared with this checkout")
    else:
        print(f"[oink] BASE: HEAD={state.head} remote-main={state.remote} ahead={state.ahead} behind={state.behind} "
              f"pages_behind={len(state.stale)} assets_behind={len(state.stale_assets)} pages_with_unmerged_edits={len(state.unmerged)} "
              f"merged_files_missing={len(state.missing)} local_only_pages={len(state.local_only)}")
        if state.native_on_remote is None:
            print("[oink] WARN: hand-written page paths could not be verified. Edit and history links are hidden.")
        if state.behind:
            print(f"[oink] WARN: the mirror is {state.behind} commit(s) behind remote main; affected pages carry a notice. "
                  f"Run `{PULL_ADVICE}` in this checkout to clear it.")
    warnings = [note[len(WARN_PREFIX):] for note in notes if note.startswith(WARN_PREFIX)]
    swallowed = [note[len(LOST_PREFIX):] for note in notes if note.startswith(LOST_PREFIX)]
    tables = [note for note in notes if not note.startswith((WARN_PREFIX, LOST_PREFIX))]
    for text in warnings:
        print(f"[oink] WARN: {text}")
    if show_notes and tables:
        print(f"[oink] WARN: {len(tables)} source table row(s) have more cells than their header; "
              "the renderer drops the extra cells:")
        for n in tables[:10]:
            print(f"  - {n}")
    if show_notes and swallowed:
        print(f"[oink] WARN: {len(swallowed)} piece(s) of source text in angle brackets sit outside backticks; "
              "the browser reads them as HTML tags:")
        for n in swallowed[:10]:
            print(f"  - {n}")
        if len(swallowed) > 10:
            print(f"  - ... and {len(swallowed) - 10} more")
    return len(tables) + len(swallowed)


if __name__ == "__main__":
    sys.exit(main())
