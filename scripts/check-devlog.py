#!/usr/bin/env python3
"""Lint the hand-written pages of the docs site so stale or malformed records are caught by a script.

Covers site/content/devlog/, site/content/context/ and site/content/AGENTS.md (the mirrored
sections plan/, decisions/, design/ are generated and checked by sync-oink-docs.py --check).

Checks (ERROR fails the run, WARN does not):
  front-matter  a block Hugo can build (closed, "key: value" lines, values that need quotes quoted); two site
                conventions on top: a date is an ISO date (2026-12-10, or with a time down to the second) and a
                top-level key is plain or quoted text. A draft or weight Hugo would misread is a WARN. Title and
                description present; a dated file name carries the same date; a publish date that has not
                come or an expiry date that has passed (Hugo leaves such a page out without a word)
  status        dated pages declare doc_status: 现行 | 快照 | 已被取代; 已被取代 names its successor
  required      architecture/, audits/, reports/ pages carry the mandatory blocks, each with content
                (devlog/workflow.md §四): conclusion callout, comparison table, Mermaid diagram,
                the "what if this is wrong" section and the evidence table
  pending-pr    a pull request written as pending that is already merged on remote main
  commit        a baseline commit that is on neither repository's remote main
  draft-age     draft: true for more than DRAFT_DAYS days
  idle          a dated page still marked 现行 that nobody touched for IDLE_DAYS days
  link          a link to a page, built output or anchor that does not exist; a link from a finished
                page to a draft (absent from the production build); a link from a standing page to a
                change record that leaves the site when the 14-day window moves on
  fields        {.fields} under a table of four or more columns (it is rendered as a field list)
  raw-html      text in angle brackets outside backticks that the browser reads as an HTML tag: a
                placeholder such as <platform> does not show, an unclosed <code> changes the rest of the page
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
import difflib
import importlib.util
import json
import os
import posixpath
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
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
TEMPLATE = CONTENT / "devlog" / "reports" / "report-template.md"      # a report copied from it must not keep its prompts
STATUSES = ("现行", "快照", "已被取代")
DRAFT_DAYS = 7
IDLE_DAYS = 14

# Both repositories moved to a new GitHub account on 2026-11-13 and their pull-request numbers started
# again from 1. History before these commits belongs to the old numbering: "#48" there is another
# pull request, so only commits after the boundary say which of today's numbers are merged.
MIGRATION_BASE = {"plan": "62b5c99", "code": "0bea8205d"}

DATED = re.compile(r"(\d{4})(\d{2})(\d{2})-")
ANCHOR = re.compile(r"\{[^}\n]*?#([^\s}.#]+)[^}\n]*\}")             # {#id}, {#id .class}, {.class #id}
# Target of an inline link or image: <written in angle brackets> or bare, then an optional "title", 'title' or (title).
LINK = re.compile(r"\]\((?:<([^>\n]*)>|([^)\s]+))(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\)")
EXTERNAL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:|//")              # a scheme, or a host without one
HEADING = re.compile(r"(#{1,6})\s+(.*?)\s*(?:\{([^}]*)\})?\s*\Z")
CALLOUT_HEAD = re.compile(r"\s*>\s*\[![A-Za-z]+\][+-]?(.*)")
# The delimiter row of a table, also inside a quote or callout ("> | --- |") and without outer pipes ("--- | ---").
TABLE_RULE = re.compile(r"\s*(?:>\s*)*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*\Z")
SETEXT_RULE = re.compile(r" {0,3}(=+|-+)\s*")
# Dates are written one way on this site: 2026-12-10, or with a time down to the second (2026-12-10T10:00:00+08:00).
# These are the ISO shapes hugo v0.171 was shown to build: once a time is written its seconds are too; after "T" an
# offset follows directly, after a space it may also follow one space ("+08:00", "+0800"). The one zone name taken
# is the site's own, as Go prints it: "+0800 CST". Any other name is refused: Hugo fails on most of them, and
# reads "+0800 UTC" as UTC, eight hours off what is written.
# Hugo reads a few other layouts as well (RFC 1123, "10 Dec 2026", a whole number as a Unix time). They are refused
# here too: no page of this site means them, and telling which of them Hugo accepts would take a copy of Go's date
# parser (two attempts at one let wrong hours, lower-case zones and "31 Feb" through).
ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})(?:(T| +)(\d{1,2}):(\d{2}):(\d{2})(?:\.\d+)?(.*))?\Z")
T_ZONE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2})?")
SPACE_ZONE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2}| [+-]\d{2}:\d{2}| [+-]\d{4}| \+0800 CST)?")
SITE_ZONE = timezone(timedelta(hours=8))       # timeZone: Asia/Shanghai in site/hugo.yml (it has no daylight saving)
PUBLISH_KEYS = ("publishdate", "pubdate", "published", "date")      # the first one set is the day Hugo publishes the page
EXPIRY_KEYS = ("expirydate", "unpublishdate")
DATE_KEYS = {"date", "lastmod", "publishdate", "pubdate", "published", "expirydate", "unpublishdate", "modified"}
NULLS = {"", "~", "null", "Null", "NULL"}
WEIGHT = re.compile(r"[-+]?(?:0x[0-9a-fA-F_]+|0o[0-7_]+|\d[\d_]*)(?:\.0*)?")
# A mapping key: quoted, or plain (no ": " or " #" inside; a colon followed by a non-space is part of it).
KEY = re.compile(r"(?P<key>\"(?:[^\"\\]|\\.)*\"|'(?:[^']|'')*'"
                 r"|[^\s#'\"\[\]{},|>@`%](?:[^:\s]|[ \t]+(?=[^\s#:])|:(?=\S))*?)[ \t]*:(?:[ \t]+(?P<value>.*))?\Z")
PROPERTIES = re.compile(r"^(?:[&!]\S*(?:\s+|\Z))+")              # anchors and tags in front of a value
BLOCK_HEADER = re.compile(r"[|>](?:[1-9][+-]?|[+-][1-9]?)?(?:\s+#.*)?\s*")
DQ_ESCAPES = set("0abt\tnvfre \"/\\N_LPxuU\n")                    # what may follow a backslash inside double quotes
# Raw HTML in Markdown reaches the browser as written (the site renders with goldmark's `unsafe: true`, which
# "<br>" in a table cell and "<details>" need). So does a placeholder written outside backticks: "<platform>" is
# an element the browser does not know and its text never shows; "<code>" opens an element nothing closes, and
# the rest of the page is set in code type. A tag is what CommonMark calls one: a name of ASCII letters, digits
# and hyphens, then attributes. "<编号>", "<a / b>", "<https://x>" and "a < b" are text and are left alone, and so
# is what follows "{{" (a shortcode) or, outside an HTML block, a backslash ("\<n>"; "\\<n>" is a backslash and a tag).
HTML_VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
HTML_TAGS = HTML_VOID | frozenset("""
    a abbr address article aside audio b bdi bdo big blockquote body button canvas caption center cite code colgroup
    data datalist dd del details dfn dialog div dl dt em fieldset figcaption figure font footer form h1 h2 h3 h4 h5 h6
    head header hgroup html i iframe ins kbd label legend li main map mark math menu meter nav noscript object ol optgroup
    option output p picture pre progress q rp rt ruby s samp script search section select slot small span strike strong
    style sub summary sup svg table tbody td template textarea tfoot th thead time title tr tt u ul var video""".split())
# Elements HTML lets you leave unclosed ("<ul><li>a<li>b</ul>"). Three of them are never elements of their own
# inside a page's body, so the browser drops the tag wherever it is written.
END_OPTIONAL = frozenset("body caption colgroup dd dt head html li optgroup option p rp rt tbody td tfoot th thead tr".split())
PAGE_FRAME = frozenset("head body html".split())
BARE_VOID = frozenset("br hr wbr".split())                      # void elements that mean something without attributes
HTML_TAG = re.compile(r"(?<!\{\{)<(/?)([A-Za-z][A-Za-z0-9-]*)"
                      r"((?:\s+[A-Za-z_:][\w.:-]*(?:\s*=\s*(?:[^\s\"'=<>`]+|'[^']*'|\"[^\"]*\"))?)*)\s*/?>")
QUOTE_MARK = re.compile(r"[ \t]{0,3}>[ \t]?")                       # one level of quote or callout in front of a line
LIST_MARK = re.compile(r"([-*+]|\d{1,9}[.)])([ \t]+|$)")             # a list item's marker, its indentation taken off
BREAK = re.compile(r"#{1,6}(?:[ \t]|$)|(?:[-*_][ \t]*){3,}$|=+[ \t]*$")     # a heading or a rule: no paragraph to carry on
BLOCK_ELEMENTS = (r"address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir"
                  r"|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe"
                  r"|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|search|section|summary"
                  r"|table|tbody|td|tfoot|th|thead|title|tr|track|ul")
# A line that is a block of its own or opens one, so the paragraph above it does not run on into it: a heading, a
# list item, a rule, an attribute line, and the HTML that CommonMark lets interrupt a paragraph (a comment, <pre>
# and the like, a block-level element). "<platform>` 结束" is none of these and carries the paragraph on, and so
# does a table row: a table is a paragraph with a delimiter row in it. Matched against a line without its quote
# marks and indentation.
BLOCK_START = re.compile(
    r"(?:#{1,6}(?:[ \t]|$)|(?:[-*+]|\d{1,9}[.)])(?:[ \t]|$)|(?:[-*_][ \t]*){3,}$|\{[^{}]*\}[ \t]*$"
    r"|<!--|<\?|<![A-Za-z\[]|<(?:script|pre|style|textarea)(?:[ \t>]|$)|</?(?:" + BLOCK_ELEMENTS + r")(?:[ \t>]|/>|$))", re.I)
ONE_LINE_BLOCK = re.compile(r"(?:#{1,6}(?:[ \t]|$)|(?:[-*_][ \t]*){3,}$|\{[^{}]*\}[ \t]*$)")
# An HTML block, as CommonMark reads one: it runs from a line that opens with one of these to the text that ends
# it, and what stands inside is HTML as written, so a backtick makes no code span there
# ("<summary>`<platform>`</summary>" under "<details>" loses the placeholder). A block-level element, or any one tag
# alone on its line, opens a block that ends at the next blank line.
HTML_OPEN = ((re.compile(r"<(script|pre|style|textarea)(?:[ \t>]|$)", re.I), ""),        # "": ends at its own end tag
             (re.compile(r"<!--"), "-->"), (re.compile(r"<\?"), "?>"),
             (re.compile(r"<!\[CDATA\["), "]]>"), (re.compile(r"<![A-Za-z]"), ">"))
HTML_BLOCK = re.compile(r"</?(?:" + BLOCK_ELEMENTS + r")(?:[ \t>]|/>|$)", re.I)
LONE_TAG = re.compile(r"(?:<[A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z_:][\w.:-]*(?:\s*=\s*(?:[^\s\"'=<>`]+|'[^']*'|\"[^\"]*\"))?)*\s*/?>"
                      r"|</[A-Za-z][A-Za-z0-9-]*\s*>)[ \t]*$")
# "[text](<a file.md>)" and "[name]: <a file.md>": a link target written in angle brackets, not a tag. Nor is
# what stands in a link's title.
LINK_TARGET = re.compile(r"(\[(?:[^\[\]]|\[[^\[\]]*\])*\]\()<[^<>\n]*>(?=[ \t]*(?:\)|[\"'(]))")
LINK_TITLE = re.compile(r"(\[(?:[^\[\]]|\[[^\[\]]*\])*\]\((?:<[^<>\n]*>|[^\s<>]+)[ \t]+)"
                        r"(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\))(?=[ \t]*\))")       # [text](/x/ "a title"): shown as a tooltip, escaped
LINK_NAMED = re.compile(r"((?:[ \t]{0,3}>[ \t]?)*[ \t]{0,3}\[[^\]\n]+\]:[ \t]*)<[^<>\n]*>")
# A table, as goldmark reads one: a paragraph in which some line is a delimiter row ("| --- | :-: |", or without
# the outer pipes; dashes alone under a line of text make that line a heading). The line above it is the header
# and may not have more cells than the delimiter row; the lines below are rows up to the end of the paragraph,
# pipes or not, and a cell beyond the last column is dropped. A pipe after a backslash is text.
DELIMITER_ROW = re.compile(r"\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
CELL_EDGE = re.compile(r"(?<!\\)\|")
# What a browser does not show as text: a comment, and the inside of an element that holds another language.
# A comment that opens a line is a block and runs to its "-->", blank lines and all; one inside a sentence ends
# within its paragraph or is no comment; "<!-->" and "<!--->" are comments with nothing in them. An element is skipped only when it is closed: "<svg>" alone in a sentence
# is a tag nothing closes.
HIDDEN = re.compile(r"<!---?>|^(?:[ \t]{0,3}>)*[ \t]*<!--.*?-->|<!--(?:(?!\n[ \t]*\n).)*?-->"
                    r"|<(svg|math|script|style)\b[^<>]*>.*?</\1\s*>", re.S | re.I | re.M)
BUILT_NAMES = ("index.md", "index.xml", "llms.txt", "llms-full.txt", "navigation.json")     # outputs Hugo builds
# "#48" as a pull request: after "PR", or after anything but a Latin word character or a URL / anchor /
# entity character. A Chinese character in front ("规划#48", "等#1150") is fine.
PR_REF = re.compile(r"(?:(?<=PR)|(?<![A-Za-z0-9_\]{&/#]))#(\d{1,5})(?!\d)")
SEGMENT = re.compile(r"[|。；;]")
# Where a clause or a table cell ends: what a status word said of a pull request is followed by ("#1150 仍在途，…").
CLAUSE_END = r"(?=\s*(?:$|[，。；;、,.|！!）)」”（(]))"
# "not merged" is said with several verbs (合并 / 合入 / 并入 / 合进 / 入主干 / 进主干); each of them negated is a waiting
# word, and so is the short "还没合" where the clause ends on it.
NOT_YET = (r"(?:(?:待|尚未|还没有|还没|没有|没|未)(?:合并|合入|并入|合进|入主干|进主干|落主干)"
           r"|(?:尚未|还没有|还没)合" + CLAUSE_END + r")")
# A merge spoken of as a point in time says the pull request is still open only when what follows is still to be
# done or must wait for it: "合并后再发布", "合并之后开工", "合并前不要发布", "合并之前，不视为已生效". "合并后主干全绿", "合并后的主干是 …",
# "合并前跑的校验" and "合并前后的对比" tell of a merge that has happened, and so does "合并后" that closes its
# clause ("#46 合并后，主干全绿"; see HAPPENED).
TO_COME = r"(?:再|才|方可|方能|需|要|须|应|可以|可|能|即可|开工|发布|发版|上线|启动|开始|起|补|回归)"
NOT_BEFORE = r"(?:不|别|勿|禁止|先|须|需|要|应|必须|务必|暂)"
# "等 … 合并" waits for a merge; "等 CI 全绿后已合并" and "等评审收口后合并了" tell of one that came.
# "在途" is said of pull requests and of money alike (在途订单、在途科目、在途名额), "评审中" of a pull request under
# review and of what a review found ("评审中提出的意见"): each is a waiting word only where it ends a clause or is
# followed by what a pull request is.
PENDING = re.compile(NOT_YET + r"|等(?:(?!已)[^，。；|]){0,8}(?:合并|合入)(?!了)"
                     r"|合并(?:进主干|入主干)?之?(?:前[，,\s*_]*" + NOT_BEFORE + r"|后\s*" + TO_COME + r")"
                     r"|在途(?:" + CLAUSE_END + r"|(?=\s*(?:中|的?\s*(?:PR\b|任务|分支|改动|提交))))"
                     r"|待评审|(?<!的)评审中(?:" + CLAUSE_END + r"|(?=\s*的?\s*(?:PR\b|状态)))"
                     r"|\bOPEN\b|(?i:\bnot\s+(?:yet\s+)?merged\b|\bunmerged\b)"
                     r"|已开[^，。；|]{0,10}(?:未合|待)|只差标签|等标签|待挂标签")
# "merged" is said with the same verbs: 已并入主干、已经进了主干、合入主干了、早已合入 ...
MERGED = re.compile(r"已先?合并|已压缩合并|合并于|已合入|已入主干|已于[^，。；|]{0,16}合并|已随[^，。；|]{0,12}合并|已经合并|merged"
                    r"|(?<![将拟划计定])于\s*\d[\d\s:\-/.年月日号]*(?:合并|合入)(?!之?前)"         # "于 12-07 合并": on a day that has been
                    r"|已经?被?(?:合并|合入|并入|合进|进了?|落|入)了?[进入]?主干|已经?被?(?:合入|并入)|早(?:已|就)(?:合并|合入|并入)"
                    r"|(?<![未没待不还合并])(?:合入|并入|合进|进|入|落)了?主干了|(?<![未没待不还])(?:被合入|被并入|并入了|合进了|进了)主干",
                    re.I)
# A merge that has happened and closes its clause ("#1170 合并了，…", "合入后，…", "进了主干，…"): that clause is
# done with its number. A merge verb used as a noun or a plan ("合并脚本", "合并冲突", "计划周五合并"), a merge still
# to come ("合入后需要回归") or one with an object ("合入了两个修复") is not.
HAPPENED = re.compile(r"(?:(?:合并|合入|并入|合进)(?:了|之?后)|进了主干)\s*$")
# A waiting word used to describe something else: "识别未合入的 PR", "清理未并入主干分支", "修未合入主干时的回滚",
# "修复了待合并队列的排序".
DESCRIBES = re.compile(r"(?:主干)?\s*(?:的|时|说法|PR\b|分支|提交|草稿|改动|标记|队列|列表|清单|状态|数量)")
# ... but only where the clause has a verb that does something to it (ACTS): "#1150 这个在途的 PR 要先看" and
# "#1150 仍有待合并的改动" have none and are said of the number. So is a waiting word with nothing but a copula
# or an adverb between the start of its clause and it ("#1150 是还没合并的 PR", "#1150 尚未合并时不要发布").
ACTS = re.compile(r"识别|清理|修|统计|处理|补|去掉|删|加|给|允许|列出|记录|把|新增|支持|改|让|检查|跳过|收录|对")
# "在途" written onto words that do something to it, or book it, names a state of money: "拆成可用与在途",
# "记为在途", "提现在途". After a space or a comma, or with only an adverb in front ("仍在途"), it is said of the number.
MONEY_STATE = re.compile(ACTS.pattern + r"|记为|记作|拆成|拆为|分为|计入|转入|提现|订单|余额|金额|资金")
CLAIM_LEAD = re.compile(r"\s*(?:(?:目前|当前|现在|现|仍然|仍旧|仍|依然|依旧|还是|还在|还|在|暂时|暂|均|都|也|则|是|为|处于|属于"
                        r"|一个|一条|一张|一份|个|条|张|份)\s*)*")
SETTLED = re.compile(r"已完成|已落地|已收口|\bdone\b", re.I)            # a table row that says so is not waiting on its PR
NEGATED = re.compile(r"(?:没有|未见|尚未出现|尚无|不再有|并无)[^，。；|]{0,12}$")
STATUS_LEAD = re.compile(r"(?P<word>已合并|已压缩合并|已合入|" + NOT_YET + r"|在途|待评审|评审中)"
                         r"(?:的|有|为|是|见|：|:|\s|\[|PR|主干|规划仓库|代码仓库|规划|代码)*$")       # "[": the number is a link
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
    faults: List[Tuple[int, str]] = field(default_factory=list)     # what Hugo would refuse in the front matter
    cautions: List[Tuple[int, str]] = field(default_factory=list)   # what it builds but likely misreads

    @property
    def draft(self) -> bool:
        """draft as Hugo reads it: true, t or a non-zero number; anything else is false."""
        value = self.front.get("draft", "")
        return value.lower() == "true" or value in ("t", "T") or bool(re.fullmatch(r"[-+]?\d+", value) and int(value))

    @property
    def name(self) -> str:
        return Path(self.rel).name

    @property
    def dated(self) -> Optional[str]:
        match = DATED.match(self.name)
        return "-".join(match.groups()) if match else None

    def walk(self) -> Iterable[Tuple[int, str, str]]:
        """(line number, text, "body" | "open" | "inside" | "close") for each body line, by fenced code block.

        A fence closes on a line of the same character, at least as long, with nothing after it and no more
        than three columns further in, so a four-backtick block that shows a three-backtick example stays one
        block. A fence may stand inside
        a quote or a callout ("> ```") or open a list item ("- ```"); the block then also ends where the quote or
        the item does. A line that opens with backticks and has more of them further on ("```a``` 说明") is a
        paragraph that starts with a code span. Inside an HTML block ("<details>" and the lines under it, up to
        the next blank line) a fence is text like any other: Markdown is not read there.
        """
        # An open fence: its character, its length, the quote depth and the list item column it opened at, and
        # the column of the fence itself.
        fence: Optional[Tuple[str, int, int, int, int]] = None
        # An open HTML block: what ends it ("" = a blank line), its quote depth and its list item column.
        html: Optional[Tuple[str, int, int]] = None
        above: Optional[Tuple[str, int]] = None     # the paragraph line above, without quote marks and indentation, and its quote depth
        for number in range(self.body_start, len(self.lines) + 1):
            line = self.lines[number - 1]
            if fence is not None:
                inner, depth = unquoted(line, fence[2])
                if depth < fence[2] or inner.strip() and indentation(inner) < fence[3]:
                    fence = None                    # the quote or the list item is over, and the code block inside it with it
                else:
                    stripped = inner.lstrip()
                    run = re.match(r"(`{3,}|~{3,})", stripped)
                    if run and run.group(1)[0] == fence[0] and len(run.group(1)) >= fence[1] \
                            and stripped[len(run.group(1)):].strip() == "" and indentation(inner) <= fence[4] + 3:
                        fence = None
                        yield number, line, "close"
                    else:
                        yield number, line, "inside"
                    continue
            inner, depth = unquoted(line)
            plain = inner.lstrip(" \t")
            if html is not None:
                if depth >= html[1] and (html[0] or plain) and (not plain or indentation(inner) >= html[2]):
                    yield number, line, "body"
                    if html[0] and html[0] in plain.lower():
                        html = None
                    continue
                html = None                         # a blank line, or the quote or the list item it stood in is over
            text, column = item_text(inner)
            stripped = text.lstrip(" \t")
            carries = above is not None and depth <= above[1] and not ONE_LINE_BLOCK.match(above[0])
            above = (plain, depth) if plain else None
            opened = html_block(stripped, fresh=not carries or column > 0) if indentation(text) < 4 else None
            run = re.match(r"(`{3,}|~{3,})", stripped)
            if opened is not None:
                if not opened[1]:
                    html = (opened[0], depth, column)
                above = None
                yield number, line, "body"
            elif run and not (run.group(1)[0] == "`" and "`" in stripped[run.end():]):      # "```a``` b" is a code span
                fence = (run.group(1)[0], len(run.group(1)), depth, column, column + indentation(text))
                above = None
                yield number, line, "open"
            else:
                yield number, line, "body"

    def body(self) -> Iterable[Tuple[int, str]]:
        """(line number, text) of body lines outside fenced code blocks."""
        return ((number, line) for number, line, state in self.walk() if state == "body")

    def fences(self) -> List[Tuple[int, str, List[str]]]:
        """(opening line number, info string, content lines) of each outermost fenced code block, ``` or ~~~.
        The quote marks in front of a block that stands inside a quote are left out."""
        found: List[Tuple[int, str, List[str]]] = []
        depth = 0
        for number, line, state in self.walk():
            if state == "open":
                inner, depth = unquoted(line)
                found.append((number, item_text(inner)[0].lstrip().lstrip("`~").strip(), []))
            elif state == "inside":
                found[-1][2].append(unquoted(line, depth)[0])
        return found


def unquoted(line: str, depth: Optional[int] = None) -> Tuple[str, int]:
    """`line` without the quote marks in front of it ("> ", one for each level of quote or callout), and how many
    were taken off: all of them, or `depth` at most."""
    taken = 0
    while depth is None or taken < depth:
        mark = QUOTE_MARK.match(line)
        if not mark:
            break
        line, taken = line[mark.end():], taken + 1
    return line, taken


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def indentation(text: str) -> int:
    """How many columns of white space `text` opens with; a tab runs to the next multiple of four."""
    width = 0
    for character in text:
        if character == " ":
            width += 1
        elif character == "\t":
            width += 4 - width % 4
        else:
            break
    return width


def item_text(inner: str) -> Tuple[str, int]:
    """`inner` (a line without its quote marks) without the list markers it opens with, and the column at which
    the text of the innermost of those items starts: 0 where the line opens no list item. "- ```" and
    "2. <details>" open an item with a block, and that block ends where the item does."""
    column = 0
    while True:
        text = inner.lstrip(" \t")
        mark = LIST_MARK.match(text)
        gap = indentation(mark.group(2)) if mark else 0
        if not mark or not 1 <= gap <= 4 or not text[mark.end():].strip():
            return inner, column
        column += indentation(inner) + len(mark.group(1)) + gap
        inner = text[mark.end():]


def front_value(raw: str) -> str:
    """A scalar the way YAML reads it: tags and anchors, quotes and a trailing ' # comment' dropped."""
    value = PROPERTIES.sub("", raw.strip(), count=1)
    if value.startswith("#"):
        return ""                               # "key: # note" has no value
    if len(value) >= 2 and value[0] in "'\"":
        end = quote_end(value)
        if end > 0:
            inner = value[1:end]
            return inner.replace("''", "'") if value[0] == "'" else re.sub(r"\\(.)", r"\1", inner)
    return re.split(r"\s+#", value, maxsplit=1)[0].rstrip()


def quote_end(raw: str) -> int:
    """Index of the quote that closes the scalar opened by raw[0]; -1 when it is never closed."""
    quote, index = raw[0], 1
    while index < len(raw):
        if quote == '"' and raw[index] == "\\":
            index += 2
        elif raw[index] == quote:
            if quote == "'" and raw[index + 1: index + 2] == "'":       # '' is a quote inside single quotes
                index += 2
            else:
                return index
        else:
            index += 1
    return -1


def flow_end(raw: str) -> int:
    """Index of the bracket that closes the flow list or map opened by raw[0], quotes aside; -1 when it never closes."""
    depth, index, opening = 0, 0, True         # opening: an item starts here, so a quote would open a scalar
    while index < len(raw):
        char = raw[index]
        if char in "'\"" and opening:           # elsewhere a quote is just a character ("it's")
            end = quote_end(raw[index:])
            if end < 0:
                return -1
            index += end
            opening = False
        elif char in "[{":
            depth += 1
            opening = True
        elif char in "]}":
            depth -= 1
            if depth == 0:
                return index
        elif char in ",:":
            opening = True
        elif not char.isspace():
            opening = False
        index += 1
    return -1


def value_faults(lines: List[str], index: int, end: int, raw: str, owner: int, item: bool,
                 flush: bool) -> Tuple[List[Tuple[int, str]], int, bool, str]:
    """Check the value written on lines[index] after 'key:' (or after '- ' when `item`), with the lines it runs on to.

    `owner` is the column of the key or dash the value belongs to: lines indented deeper continue the value.
    `flush`: the line starts at column 0. Returns (faults, index of the next line to read, whether nested
    lines follow, the value the way YAML reads it).
    """
    number = index + 1
    rest = PROPERTIES.sub("", raw, count=1)                 # "&anchor" and "!!tag" go in front of the value
    if not rest or rest.startswith("#"):
        return [], index + 1, True, ""
    first = rest[0]
    if first in "|>":
        found = [] if BLOCK_HEADER.fullmatch(rest) else \
            [(number, "块标量的 | 或 > 后面只能跟 +、- 或一位缩进数字（再加注释）；正文要另起一行并缩进")]
        after = index + 1
        while after < end and (not lines[after].strip() or indent_of(lines[after]) > owner):
            after += 1
        return found, after, False, " ".join(line.strip() for line in lines[index + 1: after] if line.strip())
    if first in "'\"[{":
        # A quoted or bracketed value may run on over the following lines, at any indentation, until it closes.
        quoted = first in "'\""
        text, last = rest, index
        close = quote_end(text) if quoted else flow_end(text)
        while close < 0 and last + 1 < end:
            last += 1
            text += "\n" + lines[last]
            close = quote_end(text) if quoted else flow_end(text)
        if close < 0:
            return [(number, "引号没有闭合" if quoted else "方括号或花括号没有闭合")], index + 1, False, front_value(rest)
        found = []
        for escape in re.finditer(r"\\(.)", text[1:close], re.S) if first == '"' else []:
            if escape.group(1) not in DQ_ESCAPES:
                found.append((number, f"双引号里的 {escape.group(0)} 不是 YAML 认得的转义：反斜杠本身写成两个，或改用单引号"))
                break
        tail = text[close + 1:]
        if tail.strip() and not re.match(r"\s+#", tail):
            found.append((last + 1, "引号后面还有内容；整个值放进一对引号里" if quoted
                          else "括号闭合以后还有内容；整个值放进一对引号里"))
        return found, last + 1, False, front_value(re.sub(r"[ \t]*\n[ \t]*", " ", text[:close + 1]))
    found = []
    plain = re.split(r"\s+#", rest, maxsplit=1)[0]
    alias = re.match(r"\*([^\s,\[\]{}]+)", rest)
    if first in "@`" or (first == "%" and flush) or re.match(r":(?:\s|\Z)", rest) \
            or (not item and re.match(r"[-?](?:\s|\Z)", rest)):
        found.append((number, f"值以「{first}」开头，YAML 读不了，要加引号"))
    elif re.search(r":(?:\s|\Z)", plain):
        found.append((number, "值里有冒号加空格（或以冒号结尾），YAML 会当成嵌套的键；整个值加引号"))
    elif alias and not re.search("&" + re.escape(alias.group(1)) + r"(?![^\s,\[\]{}])", "\n".join(lines[1:index])):
        found.append((number, f"别名 *{alias.group(1)} 前面没有定义锚点 &{alias.group(1)}"))
    # A plain value may run on over deeper-indented lines; one of them shaped like "key: value" breaks it.
    after = index + 1
    while after < end and (not lines[after].strip() or indent_of(lines[after]) > owner):
        text = lines[after].strip()
        if text and not found and not text.startswith("#") and not re.match(r"-(?:\s|\Z)", text) and KEY.match(text):
            found.append((after + 1, "上一行的值已经写完，这一行缩进后又写成「键: 值」，YAML 读不了：要嵌套就去掉上一行冒号后的值，"
                                     "要续写就给整个值加引号"))
        after += 1
    return found, after, False, front_value(rest)


def date_fault(key: str, value: str) -> Optional[str]:
    """A date not written the site's way (see ISO_DATE). Hugo stops the build on nearly all such values."""
    if key.lower() not in DATE_KEYS or value in NULLS or value.startswith("*"):
        return None                             # an alias is resolved by the caller, or reported as undefined
    wrong = f"{key} 不是本站认的日期写法：{value}（写成 2026-12-10；带时间就写到秒，如 2026-12-10T10:00:00+08:00）"
    match = ISO_DATE.match(value)
    if not match:
        return wrong
    year, month, day, gap, hour, minute, second, zone = match.groups()
    try:
        date(int(year), int(month), int(day))
    except ValueError:
        return wrong
    if gap and not (int(hour) < 24 and int(minute) < 60 and int(second) < 60
                    and (T_ZONE if gap == "T" else SPACE_ZONE).fullmatch(zone)):
        return wrong
    return None


def site_today() -> date:
    return datetime.now(SITE_ZONE).date()


def site_day(value: str) -> Optional[date]:
    """The day, in the site's time zone, of a date written the site's way; None for anything else."""
    match = ISO_DATE.match(value)
    if not match:
        return None
    year, month, day, _, hour, minute, second, zone = match.groups()
    try:
        moment = datetime(int(year), int(month), int(day), int(hour or 0), int(minute or 0), int(second or 0), tzinfo=SITE_ZONE)
    except ValueError:
        return None
    offset = re.match(r" ?(?:(Z)|([+-])(\d{2}):?(\d{2}))", zone or "")
    if offset:                                  # written with its own zone: the same moment, on the site's clock
        shift = timedelta(0) if offset.group(1) else \
            timedelta(hours=int(offset.group(3)), minutes=int(offset.group(4))) * (1 if offset.group(2) == "+" else -1)
        moment = moment.replace(tzinfo=timezone(shift)).astimezone(SITE_ZONE)
    return moment.date()


def kind_caution(key: str, value: str) -> Optional[str]:
    """A draft or weight Hugo builds with but reads as something other than what was likely meant."""
    name = key.lower()
    if value in NULLS or value.startswith("*"):
        return None
    if name == "draft" and value.lower() not in ("true", "false") and value not in ("1", "0", "t", "f", "T", "F"):
        return f"draft 只认 true 或 false，现在是 {value}：Hugo 不报错，但会按自己的规则读成 true 或 false（yes、on 都算 false）"
    if name == "weight" and not WEIGHT.fullmatch(value):
        return f"weight 要写整数，现在是 {value}：Hugo 不报错，但会读成 0 或截掉小数"
    return None


def unquote_key(key: str) -> str:
    if key[:1] == '"':
        return re.sub(r"\\(.)", r"\1", key[1:-1])
    return key[1:-1].replace("''", "'") if key[:1] == "'" else key.strip()


def read_front_matter(lines: List[str], end: Optional[int]) -> Tuple[Dict[str, str], List[Tuple[int, str]], List[Tuple[int, str]]]:
    """The top-level keys, what Hugo would refuse (faults) and what it would misread (cautions), each as (line, message).

    This is not a YAML parser. It follows block mappings and lists by indentation, quoted and bracketed
    values over several lines, block scalars (| and >) and plain values that run on, and reports slips
    that stop a Hugo build: a block that is never closed, a line that is not `key: value`, a value that
    needs quotes, a key repeated in one mapping, an alias with no anchor.

    Two things are narrower than YAML on purpose, because pages of this site never need them and Hugo stops
    on most of their forms: a top-level key is plain or quoted text (no complex key "? k", no anchor, tag or
    alias in front of a key, no list or map as a key), and a date is an ISO date (see ISO_DATE; at the top
    level and in cascade, directly, in a list item or in its params: the places Hugo reads dates from; an
    alias is read as the value its anchor marks). A nested line whose shape it does not recognise is left
    to Hugo, the final judge.
    """
    if not lines or lines[0].strip() != "---":
        return {}, [(1, "文件开头没有 front matter（第一行应为 ---）")], []
    if end is None:
        return {}, [(1, "front matter 没有结束的 ---：Hugo 会把整页当成元数据，构建不了")], []
    front: Dict[str, str] = {}
    faults: List[Tuple[int, str]] = []
    cautions: List[Tuple[int, str]] = []
    stack: List[Tuple[int, str, int, str]] = []     # open nodes above this line: (column, "key" | "item", line number, key)
    seen: Dict[int, Dict[str, int]] = {}            # keys of each mapping, by the line that opened it (0: the top level)
    awaiting = False            # the last top-level key has no value on its own line, so a list may follow at column 0
    opened = 0                  # line number of the key or dash just above whose value starts on the next line
    question = False            # the line just reported was "? key": the ": value" line after it is part of the same slip
    anchors: Dict[str, Optional[str]] = {}          # &name -> the value it marks (None: not a value on its own line)
    index = 1
    while index < end:
        line, number = lines[index], index + 1
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if re.match(r" *\t", line):
            faults.append((number, "front matter 里用了制表符缩进，YAML 只认空格"))
            index, opened = index + 1, 0
            continue
        column = indent_of(line)
        content = line[column:]
        if column and not stack:
            faults.append((number, "这一行缩进了，但上面还没有任何键"))
            index, opened = index + 1, 0
            continue
        odd = column == 0 and re.match(r"\?(?=\s|\Z)|:(?=\s|\Z)|[&!*\[{]", content)
        if odd:
            # "? key" / ": value" (a complex key), "&anchor key:", "!tag key:", "*alias:", "[a]: b", "{a: 1}: b"
            if not (question and odd.group(0) == ":"):
                faults.append((number, f"这一行以「{odd.group(0)}」开头：本站 front matter 的每一行都写成「键: 值」，键用普通文字。"
                                       "YAML 的复杂键（? 键）、键前面的锚点或标签、拿别名、列表或映射当键，本站都不用，其中几种 Hugo 构建不了"))
            question = odd.group(0) == "?"
            stack.clear()
            index, opened, awaiting = index + 1, 0, False
            while index < end and lines[index][:1] in (" ", "\t"):      # what is indented below belongs to that line
                index += 1
            continue
        question = False
        dash = re.match(r"-(?: +|\Z)", content)
        item = bool(dash)
        if dash:
            while stack and (stack[-1][0] > column or (stack[-1][0] == column and stack[-1][1] == "item")):
                stack.pop()
            if column == 0 and not awaiting:
                faults.append((number, "列表项上面没有等它的键（键那一行冒号后面应为空）"))
            while dash:                                 # "- - a": a list inside a list
                stack.append((column, "item", number, ""))
                column += dash.end()
                content = content[dash.end():]
                dash = re.match(r"-(?: +|\Z)", content)
            if not content or content.startswith("#"):
                index, opened = index + 1, number
                continue
        else:
            while stack and stack[-1][0] >= column:
                stack.pop()
        pair = KEY.match(content)
        if pair:
            key, raw = unquote_key(pair.group("key")), (pair.group("value") or "").strip()
            mapping = seen.setdefault(stack[-1][2] if stack else 0, {})
            if key in mapping:
                faults.append((number, f"键 {key} 写了两次（第 {mapping[key]} 行已有）"))
            mapping[key] = number
            found, after, nested, value = value_faults(lines, index, end, raw, column, False, not line[0].isspace())
            anchor = re.match(r"&([^\s,\[\]{}]+)", raw)
            if anchor:
                anchors[anchor.group(1)] = None if nested or found else value
            alias = re.fullmatch(r"\*([^\s,\[\]{}]+)", value)
            if alias:                       # "lastmod: *d" is read as the value the anchor marks
                value = anchors.get(alias.group(1)) or value
            top = not stack
            # Hugo reads dates at the top level and in cascade: directly under it, under one of its list items,
            # and under its params ("cascade: params: date:", "cascade: - params: date:").
            path = ["item" if kind == "item" else "params" if name == "params" else "other" for _, kind, _, name in stack[1:]]
            under_cascade = bool(stack) and stack[0][:2] == (0, "key") and stack[0][3] == "cascade" \
                and path in ([], ["item"], ["params"], ["item", "params"])
            fault = date_fault(key, value) if not found and (top or under_cascade) else None
            faults += found + ([(number, fault)] if fault else [])
            if top:
                front[key.lower()] = value
                caution = None if found or fault else kind_caution(key, value)
                if caution:
                    cautions.append((number, caution))
                awaiting = nested
            stack.append((column, "key", number, key))
            index, opened = after, number if nested else 0
            continue
        if item:
            found, after, nested, _ = value_faults(lines, index, end, content, stack[-1][0], True, not line[0].isspace())
            faults += found
            index, opened = after, number if nested else 0
            continue
        if column == 0:
            # a line with a colon whose key this check cannot place is left to Hugo
            if content[0] == "%" or not re.search(r":(?:\s|\Z)", content):
                faults.append((number, "这一行不是「键: 值」（冒号后面要有空格）"))
            awaiting = False
        elif opened and stack and stack[-1][2] == opened:       # "key:" with its value on the next line
            found, after, _, _ = value_faults(lines, index, end, content, stack[-1][0], False, False)
            faults += found
            index, opened = after, 0
            continue
        index, opened = index + 1, 0
    return front, faults, cautions


def parse_page(rel: str, text: str) -> Page:
    lines = re.split(r"\r\n|\r|\n", text.lstrip("﻿"))
    end: Optional[int] = None
    body_start = 1
    if lines and lines[0].strip() == "---":
        end = next((index for index in range(1, len(lines)) if lines[index].strip() == "---"), None)
        body_start = end + 2 if end is not None else 1
    # Without the closing line nothing below can be told apart from the body, so no key is read:
    # the page then fails on the missing block and on the missing title, not on body text.
    front, faults, cautions = read_front_matter(lines, end)
    return Page(rel, text, front, body_start, lines, faults=faults, cautions=cautions)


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
    mirrored_sections: Set[str] = field(default_factory=set)   # ... those that are section indexes
    full_text: Set[str] = field(default_factory=set)           # ... those that also build llms-full.txt
    windowed: Dict[str, str] = field(default_factory=dict)     # change-record URL -> source, kept only by the date window
    commit_on_main: Optional[object] = None      # callable(hash) -> True | False (exists, not on a main) | None (unknown)
    today: date = field(default_factory=site_today)      # in the site's time zone, where Hugo reads a bare date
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
    facts = Facts(today=site_today())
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
        indexes = {sync.target_to_url(rel) for rel in sections} \
            | {sync.target_to_url(spec.target_rel) for spec in specs if spec.target_rel.endswith("_index.md")}
        for section in MIRRORED:           # month folders and the like exist on disk once synced
            for path in (CONTENT / section).rglob("_index.md") if (CONTENT / section).is_dir() else []:
                indexes.add(page_url(path.relative_to(CONTENT).as_posix()))
        full = {sync.target_to_url(rel) for rel, meta in sections.items() if "LLMSFULL" in (meta.get("outputs") or [])} \
            | {sync.target_to_url(spec.target_rel) for spec in specs if "LLMSFULL" in (spec.extra_fm.get("outputs") or [])}
        facts.known_urls = {url.lower() for url in urls | indexes}
        facts.mirrored_sections = {url.lower() for url in indexes}
        facts.full_text = {url.lower() for url in full}
        facts.windowed = {sync.target_to_url(spec.target_rel).lower(): spec.source_rel for spec in specs
                          if spec.source_rel.startswith("docs/changes/") and spec.source_rel not in sync.PINNED_ACTIVE_CHANGES}
    except Exception:
        facts.known_urls = None
    return facts


# ---------------------------------------------------------------- checks

def check_front_matter(page: Page, today: Optional[date] = None) -> List[Finding]:
    found = []
    if page.unreadable:
        found.append(Finding("ERROR", "front-matter", page.rel, 1, "文件不是 UTF-8 编码，读出来的内容不完整"))
    found += [Finding("ERROR", "front-matter", page.rel, number, message) for number, message in page.faults]
    found += [Finding("WARN", "front-matter", page.rel, number, message) for number, message in page.cautions]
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
    if today is not None:
        # Hugo leaves out a page whose publish date has not come or whose expiry date has passed (the site is
        # built without --buildFuture and --buildExpired), and says nothing. Judged by the day: a publish time
        # later today is let through, the page is on the site within hours; an expiry date of today is not, the
        # page is off the site from midnight, or from the time written.
        key, day = next(((key, site_day(page.front[key])) for key in PUBLISH_KEYS if page.front.get(key) not in NULLS | {None}),
                        ("", None))
        if day and day > today:
            found.append(Finding("ERROR", "front-matter", page.rel, 1,
                                 f"{key} 是 {day.isoformat()}，今天才 {today.isoformat()}：Hugo 不构建发布日期还没到的页面，"
                                 "这一页不会出现在站点里（日期写成实际写下的那天）"))
        key, day = next(((key, site_day(page.front[key])) for key in EXPIRY_KEYS if page.front.get(key) not in NULLS | {None}),
                        ("", None))
        if day and day <= today:
            found.append(Finding("ERROR", "front-matter", page.rel, 1,
                                 f"{key} 是 {day.isoformat()}，" + ("已经过了" if day < today else "今天到期")
                                 + "：Hugo 不构建过期的页面，这一页"
                                 + ("不会出现在站点里" if day < today else "今天之内就从站点里消失（只写日期的，0 点起就没有了）")))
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


def content_text(line: str) -> str:
    """A body line without its quote, callout and list markers: what a reader sees as its text."""
    return re.sub(r"^[\s>]*(?:[-*+]\s|\d+[.)]\s)?", "", line).strip()


def bare_text(text: str) -> str:
    """Only the letters and digits of a line: emphasis, code marks, callout types, punctuation and spaces dropped."""
    return re.sub(r"\*\*|__|`|\[![A-Za-z]+\][+-]?|[\s\W_]", "", text)


def template_lines() -> Optional[Set[str]]:
    """The text lines of the report template's body, bare (see bare_text), or None when it cannot be read
    (the comparison is then skipped)."""
    try:
        template = parse_page("template", TEMPLATE.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return {bare for _, line in template.body() if (bare := bare_text(content_text(line)))}


def from_template(text: str, template: Set[str], close: bool) -> bool:
    """Whether a line is the template's own text. Compared bare, so bold, a callout type or punctuation changed
    does not hide it; with `close`, a line of six or more letters that is part of a template line, or nearly
    the same as one (a word changed: fewer than four letters that are not the template's), counts too. Four
    letters of one's own make an answer, whether written after a prompt that was kept or into its sentence
    ("如果该假设不成立，会造成用户重复入账")."""
    bare = bare_text(text)
    if bare in template:
        return True
    if not close or len(bare) < 6:
        return False
    if any(len(line) >= 6 and line in bare and len(bare) - len(line) >= 4 for line in template):
        return False                # the prompt was kept and an answer written after it

    def near(line: str) -> bool:
        if len(bare) > len(line) + 3:
            return False
        matcher = difflib.SequenceMatcher(None, bare, line, autojunk=False)
        return matcher.ratio() >= 0.8 and len(bare) - sum(block.size for block in matcher.get_matching_blocks()) < 4

    return any(bare in line or near(line) for line in template)


def headings(lines: List[str]) -> Dict[int, Tuple[int, str]]:
    """position -> (level, title) of each heading: "## title", or a line underlined with === / --- (setext)."""
    found: Dict[int, Tuple[int, str]] = {}
    for position, line in enumerate(lines):
        head = HEADING.match(line)
        if head:
            found[position] = (len(head.group(1)), head.group(2))
        elif position + 1 < len(lines) and (rule := SETEXT_RULE.fullmatch(lines[position + 1])) and line.strip() \
                and not re.match(r"\s*(?:[>|*+-]|\d+[.)]\s|$)", line) and (position == 0 or not lines[position - 1].strip()
                                                                       or position - 1 in found):
            found[position] = (1 if rule.group(1)[0] == "=" else 2, line.strip())
    return found


def check_required(page: Page) -> List[Finding]:
    if not page.rel.startswith(REQUIRED_DIRS) or page.name == "_index.md" or page.name in REQUIRED_EXEMPT:
        return []
    body = list(page.body())
    lines = [line for _, line in body]
    heads = headings(lines)
    template = template_lines()
    found = []

    def fail(number: int, message: str) -> None:
        found.append(Finding("ERROR", "required", page.rel, number, message))

    def sections(wanted) -> List[Tuple[int, int]]:
        """(first, last + 1) positions in `body` of each section whose heading matches; the heading itself excluded."""
        spans = []
        for position, (level, title) in heads.items():
            if not wanted(title):
                continue
            stop = next((later for later in sorted(heads) if later > position and heads[later][0] <= level), len(lines))
            first = position + (2 if HEADING.match(lines[position]) is None else 1)       # a setext rule is not content
            spans.append((first, stop))
        return spans

    def content(span: Tuple[int, int]) -> List[str]:
        """The lines of a section that say something. A heading, a short callout title, a table rule, an
        attribute line or an HTML comment alone is not content."""
        said = []
        for position in range(span[0], span[1]):
            line = lines[position]
            head = CALLOUT_HEAD.match(line)
            # A callout title is content once it is a whole sentence: 12 or more letters or digits, not a question.
            if head and (len(re.findall(r"\w", head.group(1))) < 12 or re.search(r"[?？]\s*$", head.group(1))):
                continue
            if position in heads or TABLE_RULE.match(line) and "|" in line or re.fullmatch(r"\s*<!--.*-->\s*", line):
                continue
            text = content_text(line)
            if text and not re.fullmatch(r"\{[^}]*\}", text) and re.search(r"\w", text):
                said.append(text)
        return said

    def rows_below(rule: int) -> List[str]:
        """Data rows of the table whose rule line (| --- | --- |) is lines[rule], quote markers removed."""
        rows = []
        for line in lines[rule + 1:]:
            cells = re.sub(r"^\s*(?:>\s*)*", "", line)
            if "|" not in cells:
                break
            if re.search(r"\w", cells):
                rows.append(cells.strip())
        return rows

    doubts = sections(lambda title: "反向质疑" in title)
    evidence = sections(lambda title: bool(re.search(r"证据边界|已实测|已真实运行", title)))
    in_evidence = {position for first, last in evidence for position in range(first, last)}
    tables = [position for position, line in enumerate(lines) if "|" in line and TABLE_RULE.match(line) and rows_below(position)]
    said = [text for span in doubts for text in content(span)]
    if not doubts:
        fail(page.body_start, "缺「反向质疑」一节（如果思路错了，最可能在哪翻车）")
    elif not said:
        fail(body[doubts[0][0] - 1][0], "「反向质疑」一节只有标题，没有内容")
    elif template and all(from_template(text, template, close=True) for text in said):
        fail(body[doubts[0][0] - 1][0], "「反向质疑」一节还是模板里的提示语：换成本次未验证的假设、最坏情况和打回信号")
    evidence_rows = [row for position in tables if position in in_evidence for row in rows_below(position)]
    if not evidence:
        fail(page.body_start, "缺「证据边界：已实测 vs 仅静态推断」一节")
    elif not evidence_rows:
        fail(body[evidence[0][0] - 1][0], "「证据边界」一节没有表格：要一张分开「已真实运行」与「仅静态推断」的表，至少一行")
    elif template and all(from_template(row, template, close=False) or re.match(r"\|?\s*示例\s*[：:]", row)
                          for row in evidence_rows):
        fail(body[evidence[0][0] - 1][0], "「证据边界」的表格只有模板里的示例行：写本次真实跑过什么、哪些只是静态推断")
    # The conclusion comes first: before the first section heading, not somewhere further down.
    first_section = min(heads, default=len(lines))
    if not any(re.match(r">\s*\[!IMPORTANT\]", line, re.I) for line in lines[:first_section]):
        fail(page.body_start, "第一个小节标题之前没有结论提示块（> [!IMPORTANT]）")
    if not any(position not in in_evidence for position in tables):
        fail(page.body_start, "没有对比表（「证据边界」一节里的那张不算）")
    diagrams = [block for _, info, block in page.fences() if re.match(r"mermaid\b", info, re.I)]
    if not any("".join(block).strip() for block in diagrams):
        fail(page.body_start, "没有 Mermaid 图" if not diagrams else "Mermaid 图是空的")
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


def waiting_word(text: str, reach: Optional[int] = None):
    """The first waiting word in `text` (within `reach` characters) that is a claim, or None.

    Not a claim: a denied one ("没有在途的 PR"), one inside quotes ("认出「未合入主干」"), one that
    describes something else ("让体检识别未合入的 PR", "清理了未并入主干的旧分支"), and "在途" as the state of
    money that the words it is written onto act on ("把余额拆成可用与在途", "新增余额状态：在途").
    """
    for match in PENDING.finditer(text):
        if reach is not None and match.end() > reach:
            break
        lead = text[: match.start()]
        if NEGATED.search(lead) or lead.count("「") > lead.count("」") or lead.count("“") > lead.count("”") \
                or lead.count('"') % 2:
            continue
        clause = re.split(r"[，,：:|]", lead)[-1]
        if DESCRIBES.match(text, match.end()) and not CLAIM_LEAD.fullmatch(clause) and ACTS.search(clause):
            continue
        if match.group().startswith("在途") and MONEY_STATE.search(re.split(r"[，,|\s]", lead)[-1]):
            continue
        return match
    return None


def says_pending(text: str) -> bool:
    return waiting_word(text) is not None


def first_clause(text: str) -> str:
    """`text` up to its first comma outside brackets, when a merge has happened before that comma.

    "#1170 合并了，A6 没合入前不能开工": once the first clause has said the number is merged, the next
    clause is about something else. "#1150 改了合并脚本，尚未合并" is not cut: the merge verb there is a noun.
    """
    depth = 0
    for index, char in enumerate(text):
        depth += (char in "（(") - (char in "）)")
        if char in "，," and depth <= 0:
            spoken = re.sub(r"「[^」]*」|“[^”]*”|\"[^\"]*\"", "", text[:index])      # a quoted term is not a verb
            return text[:index] if MERGED.search(spoken) or HAPPENED.search(spoken) else text
    return text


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
            after = first_clause(after)
            merged_at = MERGED.search(after)
            # A waiting word counts only close to the number; further on, the sentence is about something else.
            pending_at = waiting_word(after, PENDING_REACH)
            if not pending_at:
                # "#1148（CT-06，26 张），截至 12-10 未合并": a bracketed aside right after the number
                # is not distance, so the reach is measured from where the aside ends.
                aside = ASIDE.match(after)
                rest = after[aside.end():] if aside else ""
                pending_at = waiting_word(rest, PENDING_REACH)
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
    if not page.draft:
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


def heading_ids(page: Page) -> Set[str]:
    """Anchors a page answers to: the ones written as {#id}, and the ids Hugo derives for other headings.

    Hugo's rule for a heading without an id: lower case, spaces and hyphens become hyphens, letters,
    digits and underscores stay (Chinese included), everything else is dropped; a repeat gets -1, -2 …
    """
    ids = set(ANCHOR.findall(page.text))
    counts: Dict[str, int] = {}
    for _, line in page.body():
        head = HEADING.match(line)
        if not head:
            continue
        written = re.search(r"#([^\s}.#]+)", head.group(3) or "")       # {#id}, {#id .class}: the id is given
        if written:
            ids.add(written.group(1))
            continue
        text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", head.group(2))       # a link keeps its text
        text = re.sub(r"<[^>]+>|[`*~]", "", text).strip()
        base = "".join("-" if char in "- " else char.lower() for char in text if char in "- _" or char.isalnum())
        if base:
            ids.add(base if base not in counts else f"{base}-{counts[base]}")
            counts[base] = counts.get(base, 0) + 1
    return ids


@dataclass
class Site:
    """What exists on the site, as the link check needs it."""
    urls: Set[str]                      # every page and static file
    anchors: Dict[str, Set[str]]        # hand-written page -> its anchors
    sections: Set[str]                  # section indexes (they also build index.xml)
    full_text: Set[str]                 # sections that build llms-full.txt
    drafts: Set[str]                    # hand-written pages marked draft: true
    mirrored_known: bool                # False: the mirrored sections could not be listed, so links into them are not judged
    windowed: Dict[str, str] = field(default_factory=dict)

    def mirrored(self, key: str) -> bool:
        return key.startswith(tuple(f"/{section}/" for section in MIRRORED))

    def built(self, path: str) -> Optional[bool]:
        """Whether a machine-readable output exists (hugo.yml `outputs`); None when `path` is not one, or cannot be told."""
        folder, name = posixpath.split(path.lower())
        parent = folder if folder.endswith("/") else folder + "/"
        if name not in BUILT_NAMES:
            return None
        if self.mirrored(parent) and not self.mirrored_known:
            return None
        if name in ("llms.txt", "navigation.json"):
            return parent == "/"                # built for the home page only
        if name == "index.md":
            return parent in self.urls          # every page and section has a Markdown twin
        return parent in (self.sections if name == "index.xml" else self.full_text)


def check_links(page: Page, site: Site) -> List[Finding]:
    found = []
    here = own_url(page.rel)
    for number, line in page.body():
        for link in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            written = link.group(1) if link.group(1) is not None else link.group(2)
            if not written or EXTERNAL.match(written):
                continue
            bare = written.split("#")[0].split("?")[0]
            if written.startswith("/"):
                path = bare
            elif not bare:                      # "#anchor": this page
                path = here
            else:                               # relative: resolved the way a browser does, against this page's address
                path = posixpath.normpath(posixpath.join(here, bare)) + ("/" if bare.endswith("/") else "")
            anchor = written.partition("#")[2]
            key = site_key(path)
            if posixpath.basename(path.lower()) in BUILT_NAMES:
                if site.built(path) is False:
                    found.append(Finding("ERROR", "link", page.rel, number, f"链接指向站点不会生成的文件：{written}"))
                elif site_key(posixpath.dirname(path)) in site.windowed and not page.dated:
                    found.append(Finding("WARN", "link", page.rel, number, windowed_message(written)))
                continue
            if key not in site.urls:
                if not site.mirrored_known and site.mirrored(key):
                    continue
                found.append(Finding("ERROR", "link", page.rel, number, f"站内链接指向不存在的页面：{written}"))
                continue
            if anchor and key in site.anchors and anchor not in site.anchors[key]:
                found.append(Finding("WARN", "link", page.rel, number, f"目标页没有这个锚点：{written}"))
            if key in site.drafts and not page.draft and key != here:
                found.append(Finding("WARN", "link", page.rel, number,
                                     f"链接指向草稿页 {written}：正式构建（--build）不含草稿，这条链接在那里打不开；目标定稿后去掉它的 draft"))
            if key in site.windowed and not page.dated:
                found.append(Finding("WARN", "link", page.rel, number, windowed_message(written)))
    return found


def windowed_message(written: str) -> str:
    return (f"常驻页面链到变更记录 {written}：这份记录过了 14 天窗口就不在站里了，改链现行规则所在的页面，"
            "或把它加进 sync-oink-docs.py 的置顶名单")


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


def without_indented_code(lines: Iterable[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """`lines` without the indented code blocks. Blank lines stay, as "": they are where paragraphs end.

    A line is code when it stands four columns or more inside what holds it (the page, a quote, the text of a list
    item) and the line above is not a paragraph it could carry on: a blank line, a heading, a rule, or more code.
    """
    kept: List[Tuple[int, str]] = []
    # By quote depth: what the line above was ("blank", "code", "text", or "break" for a heading or a rule), and
    # the columns at which the text of the open list items starts.
    states: Dict[int, list] = {0: ["blank", []]}
    last, above = None, 0
    for number, line in lines:
        if last is not None and number != last + 1:
            kept.append((last + 1, ""))                 # a fenced block stood in between
            for state in states.values():
                state[0] = "blank"
        last = number
        if not line.strip():
            kept.append((number, ""))
            states, above = {0: ["blank", states[0][1]]}, 0         # a blank line ends every quote
            continue
        inner, depth = unquoted(line)
        rest = inner.lstrip(" \t")
        if depth < above and states[above][0] == "text" and rest and not BLOCK_START.match(rest):
            kept.append((number, line))                 # a lazy line: it carries on the paragraph inside the quote
            continue
        states = {level: state for level, state in states.items() if level <= depth}
        state = states.setdefault(depth, ["blank", []])
        above = depth
        if not rest:
            kept.append((number, line))                 # nothing but quote marks: a blank line inside the quote
            state[0] = "blank"
            continue
        before, items = state
        width = indentation(inner)
        if before != "text" or BLOCK_START.match(rest):             # anything else carries the paragraph above on
            while items and width < items[-1]:
                items.pop()
        if width >= (items[-1] if items else 0) + 4 and before != "text":
            state[0] = "code"
            continue
        mark = LIST_MARK.match(rest)
        if BREAK.match(rest):
            state[0] = "break"
        else:
            if mark:
                gap = indentation(mark.group(2))
                items.append(width + len(mark.group(1)) + (gap if 1 <= gap <= 4 else 1))
            state[0] = "text"
        kept.append((number, line))
    return kept


def html_block(text: str, fresh: bool) -> Optional[Tuple[str, bool]]:
    """What ends the HTML block that `text` (a line without quote marks and indentation) opens, and whether this
    very line does: a piece of text, or "" for the next blank line. None where the line opens no HTML block.
    One tag alone on a line opens a block only where it does not carry on a paragraph (`fresh`)."""
    for opening, end in HTML_OPEN:
        match = opening.match(text)
        if match:
            end = end or f"</{match.group(1).lower()}>"
            return end, end in text.lower()         # anywhere on the line: "<!-->" is a whole comment
    if HTML_BLOCK.match(text) or fresh and LONE_TAG.match(text):
        return "", False
    return None


def inline_text(text: str) -> str:
    """`text`, one run of inline text, with everything that is shown as written taken out: code spans are filled
    with a mark (so what stands after one is still seen to follow text), link targets in angle brackets and
    link titles with spaces. Line breaks stay where they are.

    A code span opens at a run of backticks, the first of which a backslash may turn into text, and closes at the
    next run of the same length; a run that nothing closes is text.
    """
    runs = [(match.start(), match.end()) for match in re.finditer(r"`+", text)]
    out = list(text)
    index = 0
    while index < len(runs):
        start, end = runs[index]
        if (start - len(text[:start].rstrip("\\"))) % 2:
            start += 1                                  # "\`": a backtick as text
        closer = next((later for later in range(index + 1, len(runs)) if runs[later][1] - runs[later][0] == end - start), None)
        if start == end or closer is None:
            index += 1
            continue
        for at in range(start, runs[closer][1]):
            if out[at] != "\n":
                out[at] = "·"
        index = closer + 1

    def blank(match) -> str:
        return match.group(1) + " " * (len(match.group(0)) - len(match.group(1)))

    rows = "".join(out).split("\n")
    for at, row in enumerate(rows):                     # "[name]: <target>" lines open a paragraph or follow one another
        if not LINK_NAMED.match(row):
            break
        rows[at] = LINK_NAMED.sub(blank, row, count=1)
    return LINK_TARGET.sub(blank, LINK_TITLE.sub(blank, "\n".join(rows)))


def row_cells(row: str) -> Tuple[bool, List[str], bool]:
    """A table row (a line without its quote marks) as its cells, and whether a pipe opens and closes it."""
    row = row.strip()
    opened = row.startswith("|")
    row = row[1:] if opened else row
    closed = row.endswith("|")
    return opened, CELL_EDGE.split(row[:-1] if closed else row), closed


def table_start(lines: List[str]) -> Optional[Tuple[int, int]]:
    """Where the table in a paragraph starts (the index of its header row) and how many columns it has; None
    where the paragraph holds no table."""
    for index in range(1, len(lines)):
        below = unquoted(lines[index])[0].strip()
        if DELIMITER_ROW.match(below) and re.search(r"[|:]", below):
            columns = len(row_cells(below)[1])
            return (index - 1, columns) if len(row_cells(unquoted(lines[index - 1])[0])[1]) <= columns else None
    return None


def row_text(line: str, columns: int) -> str:
    """A table row with what is shown as written taken out of each cell (a code span ends with its cell) and
    the cells beyond the last column, which are not shown at all, emptied."""
    inner = unquoted(line)[0]
    opened, cells, closed = row_cells(inner)
    cells = [inline_text(cell) for cell in cells[:columns]] + [" " * len(cell) for cell in cells[columns:]]
    return line[: len(line) - len(inner)] + "|" * opened + "|".join(cells) + "|" * closed


def shown_as_html(lines: Iterable[Tuple[int, str]]) -> List[Tuple[int, str, bool]]:
    """The lines with everything a browser shows as written, or not at all, taken out: what is left in angle
    brackets is what it reads as an HTML tag. With each line, whether it stands inside an HTML block.

    `lines` are (number, text) of the lines outside fenced code blocks. Taken out: indented code blocks, code
    spans (one may run over a line break inside a paragraph, never from one table cell into the next), link
    targets written in angle brackets, link titles, table cells beyond the last column, HTML comments, and the
    inside of a closed <svg>, <math>, <script> or <style>. Inside an HTML block nothing is taken out but those
    last two: Markdown is not read there.
    """
    kept = without_indented_code(lines)
    shown: List[Tuple[int, str]] = []
    inside: Set[int] = set()                        # the numbers of the lines of HTML blocks
    block: List[Tuple[int, str]] = []               # the lines of one paragraph: read as one run of text, or as a table
    tail: Tuple[str, int] = ("", 0)                 # the last line of `block` without quote marks and indentation, and its quote depth
    html: Optional[Tuple[str, int]] = None          # inside an HTML block: what ends it ("" = a blank line), and its quote depth

    def flush() -> None:
        if block:
            texts = [line for _, line in block]
            table = table_start(texts)
            head = len(texts) if table is None else table[0]
            out = inline_text("\n".join(texts[:head])).split("\n") if head else []
            out += [row_text(line, table[1]) for line in texts[head:]] if table is not None else []
            shown.extend(zip((number for number, _ in block), out))
            block.clear()

    for number, line in kept:
        inner, depth = unquoted(line)
        rest = inner.lstrip(" \t")
        if html is not None:
            if depth >= html[1] and (html[0] or rest):
                shown.append((number, line))
                inside.add(number)
                if html[0] and html[0] in rest.lower():
                    html = None
                continue
            html = None                             # a blank line, or the quote the block stood in is over
        if not rest:
            flush()
            shown.append((number, ""))              # an empty line, or nothing but quote marks
            continue
        carries = bool(block) and depth <= tail[1] and not ONE_LINE_BLOCK.match(tail[0])
        opened = html_block(rest, fresh=not carries)
        if opened is not None:
            flush()
            shown.append((number, line))
            inside.add(number)
            if not opened[1]:
                html = (opened[0], depth)
            continue
        if not carries or BLOCK_START.match(rest):
            flush()
        block.append((number, line))
        tail = (rest, depth)
    flush()

    text = HIDDEN.sub(lambda match: re.sub(r"[^\n]", " ", match.group(0)), "\n".join(line for _, line in shown))
    return [(number, line, number in inside) for (number, _), line in zip(shown, text.split("\n"))]


def in_a_sentence(before: str) -> bool:
    """Whether what stands before a tag on its line is text: quote marks and a list marker are not, and a tag
    right after another tag or at the start of a table cell is taken for HTML that was meant."""
    lead = re.sub(r"^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+", "", unquoted(before)[0]).rstrip()
    return bool(lead) and lead[-1] not in ">|"


def swallowed_tags(lines: Iterable[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """(line number, message) for text in angle brackets that a browser reads as an HTML tag and does not show.

    `lines` are (number, text) of the lines outside fenced code blocks; see shown_as_html for what is skipped.
    Reported: a name that is no HTML element; <head>, <body> and <html>, which a browser drops inside a page; a
    void element other than <br>, <hr>, <wbr> with no attribute; an element that is opened and never closed.
    An element whose end tag HTML lets you leave out (<p>, <li>, <td> ...) is counted as unclosed only where it
    stands bare in the middle of a sentence and outside any open element; elsewhere it is HTML written the short
    way ("<table><tr><td>a<td>b</table>"). A comment that opens a line and is never closed hides the rest of the
    page, and is reported too. Inside an HTML block backticks do not help, and the message says what does.
    """
    found: List[Tuple[int, str]] = []
    open_tags: Dict[str, List[Tuple[int, str, bool]]] = {}
    hidden = False

    def where(inside: bool) -> str:
        return "写在一段 HTML 里（那里不读 Markdown，反引号不起作用）" if inside else "写在反引号外面"

    def fix(inside: bool) -> str:
        return "把尖括号写成 &lt; 和 &gt;，或在 HTML 标签后面空一行再写正文" if inside else "用反引号包起来"

    for number, text, inside in shown_as_html(lines):
        if hidden:
            continue
        unclosed = re.match(r"[ \t]{0,3}(?:>[ \t]?)*<!--", text)
        if unclosed:                                # shown_as_html took out every comment that is closed
            found.append((number, "「<!--」后面没有「-->」：这是一个没有结束的 HTML 注释，从这一行起页面后面的内容都不显示"))
            hidden = True
            continue
        for match in HTML_TAG.finditer(text):
            lead = text[: match.start()]
            if not inside and (len(lead) - len(lead.rstrip("\\"))) % 2:
                continue                            # "\<n>": the backslash makes it text
            closing, name, attributes = match.group(1), match.group(2).lower(), match.group(3)
            written = match.group(0)
            within = any(stack for tag, stack in open_tags.items() if tag not in END_OPTIONAL)     # inside a <table>, a <div> ...
            if name not in HTML_TAGS:
                found.append((number, f"「{written}」{where(inside)}，浏览器会把它当成 HTML 标签，这几个字在页面上不显示；{fix(inside)}"))
            elif name in PAGE_FRAME:
                found.append((number, f"「{written}」{where(inside)}，浏览器在正文里遇到这个标签会直接丢掉，这几个字在页面上不显示；"
                                      f"{fix(inside)}"))
            elif name in HTML_VOID:
                if name not in BARE_VOID and not attributes.strip() and not closing:
                    found.append((number, f"「{written}」{where(inside)}，浏览器会把它当成 HTML 标签，页面上显示的不是这几个字；"
                                          f"是占位符就{fix(inside)}"))
            elif closing:
                if open_tags.get(name):
                    open_tags[name].pop()
            elif written.endswith("/>"):
                continue
            elif name not in END_OPTIONAL or not (attributes.strip() or within) and in_a_sentence(text[: match.start()]):
                open_tags.setdefault(name, []).append((number, written, inside))
    for name in sorted(open_tags):
        for number, written, inside in open_tags[name]:
            if name in END_OPTIONAL:
                found.append((number, f"「{written}」写在一句话中间，又没有对应的 </{name}>：浏览器会把它当成 HTML 标签，"
                                      f"这几个字在页面上不显示；是占位符就{fix(inside)}"))
            else:
                found.append((number, f"「{written}」{where(inside)}，又没有对应的 </{name}>：浏览器会把它当成没闭合的 HTML 标签，"
                                      f"它后面的内容都会变样；是占位符就{fix(inside)}"))
    return sorted(found)


def description_lines(page: Page) -> List[Tuple[int, str]]:
    """(line number, text) of the front matter's description, as it is rendered: the value on the line of the
    key and the lines under it, without the indentation YAML takes off. A block scalar ("|", ">-") may hold blank
    lines; its header, and a comment after a plain or a quoted value, are no part of the text."""
    found: List[Tuple[int, str]] = []
    margin: Optional[int] = None
    for number in range(2, page.body_start - 1):
        line = page.lines[number - 1]
        if found:
            if line.strip() and line[:1] not in (" ", "\t"):
                break
            indent = len(line) - len(line.lstrip(" \t"))
            if margin is None and line.strip():
                margin = indent
            found.append((number, line[min(margin or 0, indent):]))
        elif re.match(r"description[ \t]*:", line):
            value = line.split(":", 1)[1].strip()
            if BLOCK_HEADER.fullmatch(value):
                value = ""
            elif value[:1] in ("'", '"'):
                end = quote_end(value)
                value = value[: end + 1] if end > 0 else value
            else:
                value = re.split(r"\s+#", " " + value, maxsplit=1)[0]
            found.append((number, value))
    return found


def check_raw_html(page: Page) -> List[Finding]:
    """The body, and the description: the theme renders that as Markdown as well (the lead under the title, the
    cards of a section), so a placeholder outside backticks is lost there the same way."""
    found = [Finding("ERROR", "raw-html", page.rel, number, message) for number, message in swallowed_tags(page.body())]
    found += [Finding("ERROR", "raw-html", page.rel, number, "description 里的" + message)
              for number, message in swallowed_tags(description_lines(page))]
    return found


def check_fences(page: Page) -> List[Finding]:
    """A fenced code block that runs to the end of the file: every check reads what stands after its opening line
    as code, so nothing there is checked. Hugo may end the block earlier (with the list item or the quote it
    stands in), or not see a fence at all (one indented four columns is code already)."""
    opened = None
    for number, _, state in page.walk():
        opened = number if state == "open" else None if state in ("close", "body") else opened
    if opened is None:
        return []
    return [Finding("WARN", "fence", page.rel, opened, "这个代码块到文件末尾都没有结束：体检把它后面的内容都当成代码，没有检查；"
                                                       "补上结束的围栏（和开头同样的符号，缩进不比开头多出四格）")]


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
    home = {"/"}
    site = Site(
        urls=own | statics | (facts.known_urls or set()),
        anchors={own_url(page.rel): heading_ids(page) for page in pages},
        sections={own_url(page.rel) for page in pages if page.name == "_index.md"} - home | facts.mirrored_sections,
        full_text={own_url(page.rel) for page in pages
                   if page.name == "_index.md" and "LLMSFULL" in page.front.get("outputs", "")} | facts.full_text,
        drafts={own_url(page.rel) for page in pages if page.draft},
        mirrored_known=facts.known_urls is not None,
        windowed=facts.windowed,
    )
    found: List[Finding] = []
    for page in pages:
        found += check_front_matter(page, facts.today)
        found += check_status(page, site.urls, facts)
        found += check_required(page)
        found += check_pending_prs(page, facts)
        found += check_commits(page, facts)
        found += check_draft_age(page, facts)
        found += check_links(page, site)
        found += check_fields(page)
        found += check_raw_html(page)
        found += check_fences(page)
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
