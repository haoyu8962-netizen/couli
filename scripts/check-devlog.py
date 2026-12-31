#!/usr/bin/env python3
"""Lint the hand-written pages of the docs site so stale or malformed records are caught by a script.

Covers site/content/devlog/, site/content/context/ and root Markdown pages in site/content/ (the mirrored
sections plan/, decisions/, design/ are generated and checked by sync-oink-docs.py --check).

Checks (ERROR fails the run, WARN does not). The code and native repositories next to this one are read when
they are there, but what only they can tell is a WARN: the exit code comes from this repository alone.
  front-matter  a block Hugo can build (closed, "key: value" lines, values that need quotes quoted); two site
                conventions on top: a date is an ISO date (2026-12-10, or with a time down to the second) and a
                top-level key is plain or quoted text. A draft or weight Hugo would misread is a WARN. Title and
                description present; a dated file name carries the same date; a publish time that has not
                come (to the second) or an expiry date that has passed (Hugo leaves such a page out without a word)
  status        dated pages declare doc_status: 现行 | 快照 | 已被取代; 已被取代 names its successor
  required      architecture/, audits/, reports/ pages carry the mandatory blocks, each with content
                (devlog/workflow.md §四): conclusion callout, comparison table, Mermaid diagram,
                the "what if this is wrong" section and the evidence table
  pending-pr    a pull request written as pending that is already merged on remote main; a WARN when it is
                one of the code repository's
  commit        a baseline commit that is on no remote main, here or in the code and native repositories (a WARN)
  draft-age     draft: true for more than DRAFT_DAYS days
  idle          a dated page still marked 现行 that nobody touched for IDLE_DAYS days
  link          a link to a page, built output or anchor that does not exist (a page's address follows its
                url, slug and aliases); a link from a finished page to a draft or to a file built for one
                (absent from the production build); a link from a standing page to a
                change record that leaves the site when the 14-day window moves on
  fields        {.fields} under a table of four or more columns (it is rendered as a field list)
  raw-html      text in angle brackets outside backticks that the browser reads as an HTML tag: a
                placeholder such as <platform> does not show, an unclosed <code> changes the rest of the page
  redline       personal absolute paths or network addresses in a public repository
  local-only    a link to a file .gitignore keeps on this machine: an ERROR on a finished page, a WARN on a
                draft, whether or not this checkout happens to have the file. A page .gitignore keeps here
                as well may link to such files; one that is not there is then a plain dead link
  unchecked     a source the checks above need could not be read, so they did not run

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
import ipaddress
import json
import os
import posixpath
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from functools import cached_property
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import unquote

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
CONTENT = REPO_ROOT / "site" / "content"
STATIC = REPO_ROOT / "site" / "static"
GENERATED_PAGES = {"devlog/lanes.md", "devlog/now.md"}                      # written by sync-dev-lanes.py
HANDWRITTEN_DIRS = ("devlog", "context")
MIRRORED = ("plan", "decisions", "design")
REQUIRED_DIRS = ("devlog/architecture/", "devlog/audits/", "devlog/reports/")
REQUIRED_EXEMPT = {"report-template.md"}
SHORT_SINCE = "2026-12-17"      # pages dated from this day on: one screen, and only for a decision the owner has to make
SHORT_MAX = 1500                # letters and digits a reader sees, about one screen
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
HEADING = re.compile(r" {0,3}(#{1,6})\s+(.*?)\s*(?:\{([^}]*)\})?\s*\Z")      # up to three spaces in: four make code
CALLOUT_HEAD = re.compile(r"\s*(?:>\s*)+\[![A-Za-z]+\][+-]?(.*)")           # at any depth: "> > [!NOTE] title"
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
# parser (two attempts at one let wrong hours, lower-case zones and "31 Feb" through). For the same reason an offset
# is taken only within what places in the world use: at most 14 hours, and minutes below 60 (date_fault).
ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})(?:(T| +)(\d{1,2}):(\d{2}):(\d{2})(?:\.\d+)?(.*))?\Z")
T_ZONE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2})?")
SPACE_ZONE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2}| [+-]\d{2}:\d{2}| [+-]\d{4}| \+0800 CST)?")
SITE_ZONE = timezone(timedelta(hours=8))       # timeZone: Asia/Shanghai in site/hugo.yml (it has no daylight saving)
PUBLISH_KEYS = ("publishdate", "pubdate", "published", "date")      # the first one set is the day Hugo publishes the page
PUBLISH_FALLBACK = ("lastmod", "modified")      # ... and with none of them, the first of these (no "date:" key at all)
EXPIRY_KEYS = ("expirydate", "unpublishdate")
DATE_KEYS = {"date", "lastmod", "publishdate", "pubdate", "published", "expirydate", "unpublishdate", "modified"}
NULLS = {"", "~", "null", "Null", "NULL"}
# "cascade: {date: 2026-12-01}", "cascade: [{publishDate: ...}]": a cascade in braces that names a date key
FLOW_CASCADE_DATE = re.compile(r"(?is)[\[{].*?\b(?:date|publishdate|pubdate|published)\s*:")
DRAFT_TRUE = {"true", "True", "TRUE", "t", "T", "1"}            # what Hugo reads as true ("tRUE" is not)
DRAFT_FALSE = {"false", "False", "FALSE", "f", "F", "0"}
# A number YAML reads (hex, octal, binary, decimal, with "_" or a fraction): a non-zero one is a draft to Hugo
DRAFT_NUMBER = re.compile(r"[-+]?(?:0x([0-9a-fA-F_]+)|0o([0-7_]+)|0b([01_]+)|(\d[\d_]*)|([\d_]*\.[\d_]*)(?:[eE][-+]?\d+)?"
                          r"|(\.(?:inf|Inf|INF)))")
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
QUOTE_MARK = re.compile(r"[ \t]*>[ \t]?")                          # indentation is relative to the enclosing list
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
# Paired emphasis, which says nothing about a pull request: "**#48 在途**" is read as "#48 在途". Two asterisks,
# two underscores, then one asterisk or one underscore. An underscore that stands inside a word is part of it
# (snake_case, B3_03k), and a single asterisk counts only where it opens right before a non-space and closes
# right after one ("2 * 3 * 4" and "*.md" stay). Code spans are kept as written (code_spans), inside emphasis too.
EMPHASIS = (re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*"),
            re.compile(r"(?<![A-Za-z0-9])__(?=\S)(.+?)(?<=\S)__(?![A-Za-z0-9])"),
            re.compile(r"(?<!\*)\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?!\*)"),
            re.compile(r"(?<![A-Za-z0-9_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![A-Za-z0-9_])"))
# Struck-out text ("~~在途~~ 已合并") is shown crossed out: what it said has been taken back, so it is not read.
# Only a pair of two tildes is followed (checked with hugo v0.171): not three or more ("~~~在途~~~" is text), not a
# tilde after a backslash, with no space just inside the marks. A lone tilde inside the pair is struck with it
# ("~~预计 1~2 天~~").
# Not followed: goldmark also strikes between two lone tildes ("~在途~"), and pairs runs of unequal length by rules
# of its own ("~a~~"). A lone tilde is far more often a range ("1~2 天"), and read as a mark it took visible text
# with it ("1~2 天，~~已合并~~ 仍在途" lost "仍在途"), so text struck that way is read as if it were visible. Neither is
# strike-through inside strike-through ("~~a ~~b~~ c~~" leaves " c~~") nor a closing pair after an escaped
# backslash ("~~a\\~~" is struck on the site and read here).
STRUCK = re.compile(r"(?<![~\\])~~(?!~)(?=\S)(.+?)(?<=[^\s~\\])~~(?!~)")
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
FOLLOW_UP = re.compile(r"^ {0,3}>[ \t]? {0,3}\[!(?:NOTE|IMPORTANT|TIP|WARNING|CAUTION)\][+-]?\s*后续进展", re.I)
LINK_DEFINITION = re.compile(r" {0,3}\[[^\]\n]+\]:[ \t]+(?:<[^>]+>|[^\s<>]+)[ \t]*")
# A round or date alone need not refer back to this PR. Require a PR label or a
# continuation such as “本次仍未合并” before overriding the preceding merge.
CURRENT_PR = re.compile(r"\s*(?:但(?:是)?|不过|而)?\s*(?:当前|目前|现在)?\s*"
                        r"(?:(?:这一?张|本张)(?:\s*PR)?|(?:这一?[个条]|本|该|此|当前)\s*PR"
                        r"|(?:这一?次|此次|这回|本次|本轮)(?:\s*PR|(?=\s*(?:仍|还|尚|依然|暂))))", re.I)
COMMIT = re.compile(r"`([0-9a-f]{7,12})`")
BASELINE_WORD = re.compile(r"基线|主干|origin/main")
NOT_BASELINE = re.compile(r"新头|PR 头|分支|branch|本机|本地", re.I)
# A home directory with a real name in it; "<用户名>", "$USER" and the like are placeholders. The second
# form is how a project path is spelled inside tool temp directories ("-Users-<name>-…"). A home directory at
# the end of a path has no slash after it ("在 /Users/someone。"); that form is read for /Users only, since
# "/home/search" is a route of the app far more often. On Windows the backslash may be written once or escaped.
PERSONAL_PATH = re.compile(r"(?:/Users|/home)/(?![<{$…*]|\[)[^/\s`\"'）)]+/|(?<![A-Za-z0-9_.~-])/Users/[A-Za-z0-9]"
                           r"|-Users-[A-Za-z0-9._]+-|(?<![A-Za-z0-9])[A-Za-z]:[\\/]+Users[\\/]+(?![<{$%…*]|\[)[^\\/\s`\"']")
# A period after the address may end the sentence; a further number or label makes it something else.
ADDRESS = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?!\d|\.[A-Za-z0-9])")
# IPv6 as used on networks: global (2000::/3), unique local (fc00::/7) and link-local (fe80::/10). "a::b" and
# "std::move" start with none of these; ipaddress decides the rest.
ADDRESS6 = re.compile(r"(?i)(?<![0-9a-z.:])(?:[23][0-9a-f]{3}|f[cde][0-9a-f]{2})(?::[0-9a-f]{0,4}){2,7}(?![0-9a-z:])")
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
    key_lines: Dict[str, int] = field(default_factory=dict)         # top-level keys by lower-case name
    cascade: Dict[str, str] = field(default_factory=dict)           # unconditional publication defaults on this page
    read_error: str = ""

    @property
    def draft(self) -> bool:
        """draft as Hugo reads it: true, True, TRUE, t, T or a non-zero number; anything else ("tRUE", "yes",
        "1e3") is false. A number in quotes other than '1' is false to Hugo too; the lint cannot tell it from one
        without quotes, and kind_caution reports both."""
        value = self.front.get("draft", self.cascade.get("draft", ""))
        number = DRAFT_NUMBER.fullmatch(value)
        return value in DRAFT_TRUE or bool(number) and any(
            part and re.search(r"[1-9a-fA-F]" if position == 0 else r"[1-9]|inf|Inf|INF", part)
            for position, part in enumerate(number.groups()))

    @property
    def name(self) -> str:
        return Path(self.rel).name

    @property
    def dated(self) -> Optional[str]:
        match = DATED.match(self.name)
        return "-".join(match.groups()) if match else None

    @cached_property
    def blocks(self) -> List[Tuple[int, str, str]]:
        return list(self._walk())

    def walk(self) -> Iterable[Tuple[int, str, str]]:
        return iter(self.blocks)

    def _walk(self) -> Iterable[Tuple[int, str, str]]:
        """(line number, text, "body" | "indented" | "open" | "inside" | "close") for each body line.

        A fence closes on a line of the same character, at least as long, with nothing after it and no more
        than three columns further in, so a four-backtick block that shows a three-backtick example stays one
        block. A fence may stand inside
        a quote or a callout ("> ```") or open a list item ("- ```"); the block then also ends where the quote or
        the item does. A line that opens with backticks and has more of them further on ("```a``` 说明") is a
        paragraph that starts with a code span. Inside an HTML block ("<details>" and the lines under it, up to
        the next blank line) a fence is text like any other: Markdown is not read there.
        """
        # Open list item columns, by quote depth. A fence can be indented up to three extra
        # columns relative to the current item, including on a continuation line after a blank.
        lists: Dict[int, List[int]] = {}
        # Fence character, length, quote depth and list content column.
        fence: Optional[Tuple[str, int, int, int]] = None
        # An open HTML block: what ends it ("" = a blank line), its quote depth and its list item column.
        html: Optional[Tuple[str, int, int]] = None
        above: Optional[Tuple[str, int]] = None     # the paragraph line above, without quote marks and indentation, and its quote depth
        for number in range(self.body_start, len(self.lines) + 1):
            line = self.lines[number - 1]
            if fence is not None:
                inner, depth = unquoted(line, fence[2], lists=lists)
                if depth < fence[2] or inner.strip() and indentation(inner) < fence[3]:
                    fence = None                    # the quote or the list item is over, and the code block inside it with it
                else:
                    stripped = inner.lstrip()
                    run = re.match(r"(`{3,}|~{3,})", stripped)
                    if run and run.group(1)[0] == fence[0] and len(run.group(1)) >= fence[1] \
                            and stripped[len(run.group(1)):].strip() == "" and indentation(inner) <= fence[3] + 3:
                        fence = None
                        yield number, line, "close"
                    else:
                        yield number, line, "inside"
                    continue
            inner, depth = unquoted(line, lists=lists)
            plain = inner.lstrip(" \t")
            if html is not None:
                if depth >= html[1] and (html[0] or plain) and (not plain or indentation(inner) >= html[2]):
                    yield number, line, "body"
                    if html[0] and html[0] in plain.lower():
                        html = None
                    continue
                html = None                         # a blank line, or the quote or the list item it stood in is over
            # A lazy continuation may reach the left margin without ending the list
            # paragraph, even when it also omits a quote mark.
            carries = above is not None and depth <= above[1] and not ONE_LINE_BLOCK.match(above[0])
            lazy = carries and bool(plain) and not BLOCK_START.match(plain) and not re.match(r"`{3,}|~{3,}", plain)
            if lazy and depth < above[1]:
                yield number, line, "body"
                continue
            if lists and max(lists) > depth:
                lists = {level: items for level, items in lists.items() if level <= depth}
            items = lists.setdefault(depth, [])
            width = indentation(inner)
            while plain and not lazy and items and width < items[-1]:
                items.pop()
            column = items[-1] if items else 0
            if width >= column + 4:
                # A quoted fence may be the entire intervening block. Once body() removes it,
                # the next pass cannot tell that it ended an earlier list item.
                literal = plain and not (carries and depth == above[1])
                yield number, line, "indented" if literal else "body"
                if not lazy:
                    above = None
                continue
            text, item = item_text(inner)
            if item:
                items.append(item)
                column = item
            stripped = text.lstrip(" \t")
            above = (stripped, depth) if stripped else None
            opened = html_block(stripped, fresh=not carries or item > 0)
            run = re.match(r"(`{3,}|~{3,})", stripped)
            if opened is not None:
                if not opened[1]:
                    html = (opened[0], depth, column)
                above = None
                yield number, line, "body"
            elif run and not (run.group(1)[0] == "`" and "`" in stripped[run.end():]):      # "```a``` b" is a code span
                fence = (run.group(1)[0], len(run.group(1)), depth, column)
                above = None
                yield number, line, "open"
            else:
                yield number, line, "body"

    def body(self) -> Iterable[Tuple[int, str]]:
        """(line number, text) of body lines outside code blocks."""
        return ((number, line) for number, line, state in self.walk() if state == "body")

    @cached_property
    def visible(self) -> List[Tuple[int, str, bool]]:
        """Visible source by line. HTML blocks contain prose, but do not parse Markdown."""
        return shown_as_html(self.body())

    @cached_property
    def markdown(self) -> List[Tuple[int, str]]:
        """Markdown positions outside code and hidden text. Masking preserves offsets in the source."""
        return [(number, "" if inside else text) for number, text, inside in self.visible]

    def fences(self) -> List[Tuple[int, str, List[str]]]:
        """(opening line number, info string, content lines) of each outermost fenced code block, ``` or ~~~.
        The quote marks in front of a block that stands inside a quote are left out."""
        found: List[Tuple[int, str, List[str]]] = []
        depth = 0
        for number, line, state in self.walk():
            if state == "open":
                inner, depth = unquoted(line)
                found.append((number, item_text(inner)[0].lstrip(" \t").lstrip("`~").strip(" \t"), []))
            elif state == "inside":
                found[-1][2].append(unquoted(line, depth)[0])
        return found


def unquoted(line: str, depth: Optional[int] = None, *, lists: Optional[Dict[int, List[int]]] = None) -> Tuple[str, int]:
    """`line` without the quote marks in front of it ("> ", one for each level of quote or callout), and how many
    were taken off: all of them, or `depth` at most. The block readers pass their open item columns.
    Later passes replay the prefixes of lines already identified as Markdown or part of a fence."""
    taken = 0
    while depth is None or taken < depth:
        mark = QUOTE_MARK.match(line)
        if not mark:
            break
        if lists is not None:
            width = indentation(line)
            items = lists.get(taken, [])
            # A quote to the left of an item ends it. A quote at its content column
            # (or up to three columns further in) still belongs to that item.
            if items and width < items[-1]:
                if depth is not None:          # the fence's containing item ended here
                    break
                while items and width < items[-1]:
                    items.pop()
                # The old item's nested quotes ended with it, even when this
                # line opens a new quote at exactly the same depth.
                for level in list(lists):
                    if level > taken:
                        del lists[level]
            if width >= (items[-1] if items else 0) + 4:
                break
        line, taken = line[mark.end():], taken + 1
    return line, taken


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def indentation(text: str, start: int = 0) -> int:
    """How many columns of white space `text` opens with; a tab runs to the next multiple of four."""
    width = start
    for character in text:
        if character == " ":
            width += 1
        elif character == "\t":
            width += 4 - width % 4
        else:
            break
    return width - start


def item_text(inner: str) -> Tuple[str, int]:
    """`inner` (a line without its quote marks) without the list markers it opens with, and the column at which
    the text of the innermost of those items starts: 0 where the line opens no list item. "- ```" and
    "2. <details>" open an item with a block, and that block ends where the item does."""
    column = 0
    while True:
        text = inner.lstrip(" \t")
        mark = LIST_MARK.match(text)
        if not mark or not text[mark.end():].strip():
            return inner, column
        marker_end = column + indentation(inner, column) + len(mark.group(1))
        gap = indentation(mark.group(2), marker_end)
        if gap > 4:  # One column opens the item, the rest indent a literal code example.
            return inner, marker_end + 1
        column = marker_end + gap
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
    """Index of the bracket that closes the flow list or map opened by raw[0], quotes and comments aside; -1 when
    it never closes, -2 at a closing bracket of the other kind ("[a}").

    Hugo's YAML reader takes such a bracket as text in some places ("[a, b}, c]" builds, with an item "b}") and
    stops the build in others ("[\"a\"}, b]", "[a, {b: 1], c}]"). The lint asks for quotes in all of them: a
    bracket that is meant as text reads the same to every YAML reader once it stands in quotes.
    """
    expected: List[str] = []                   # the closing brackets owed, innermost last
    index, opening = 0, True                   # opening: an item starts here, so a quote would open a scalar
    while index < len(raw):
        char = raw[index]
        if char in "'\"" and opening:           # elsewhere a quote is just a character ("it's")
            end = quote_end(raw[index:])
            if end < 0:
                return -1
            index += end
            opening = False
        elif char == "#" and raw[index - 1].isspace():      # a comment runs to the end of its line, brackets and all
            index = raw.find("\n", index)
            if index < 0:
                return -1
        elif char in "[{":
            expected.append("]" if char == "[" else "}")
            opening = True
        elif char in "]}":
            if expected.pop() != char:
                return -2
            if not expected:
                return index
            opening = False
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
        while close == -1 and last + 1 < end:
            last += 1
            text += "\n" + lines[last]
            close = quote_end(text) if quoted else flow_end(text)
        if close == -2:
            after = last + 1                    # what is left of the value says nothing more: read on after it
            while after < end and (not lines[after].strip() or indent_of(lines[after]) > owner):
                after += 1
            return [(last + 1, "方括号和花括号对不上：用哪种括号开头，就要用同一种括号闭合；括号本身是文字时，给那一项加引号")], \
                after, False, front_value(rest)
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
    # No place in the world is more than 14 hours off UTC, and an hour has 60 minutes: an offset beyond that is
    # a slip, whatever Go's parser makes of it.
    offset = re.search(r"[+-](\d{2}):?(\d{2})", zone or "")
    if offset and (int(offset.group(1)) * 60 + int(offset.group(2)) > 14 * 60 or int(offset.group(2)) > 59):
        return wrong
    return None


def site_today() -> date:
    return datetime.now(SITE_ZONE).date()


def site_moment(value: str) -> Optional[datetime]:
    """The moment a date written the site's way stands for, on the site's clock (a bare date is midnight there);
    None for anything else. Never raises: one page must not stop the whole lint."""
    if date_fault("date", value):
        return None                             # reported for its writing; no moment is read from it
    match = ISO_DATE.match(value)
    if not match:
        return None
    year, month, day, _, hour, minute, second, zone = match.groups()
    fraction = re.match(r"[^.]*:\d{2}\.(\d+)", value)      # Hugo reads the fraction of a second too
    try:
        moment = datetime(int(year), int(month), int(day), int(hour or 0), int(minute or 0), int(second or 0),
                          int((fraction.group(1) + "000000")[:6]) if fraction else 0, tzinfo=SITE_ZONE)
    except ValueError:
        return None
    offset = re.match(r" ?(?:(Z)|([+-])(\d{2}):?(\d{2}))", zone or "")
    if offset:                                  # written with its own zone: the same moment, on the site's clock
        shift = timedelta(0) if offset.group(1) else \
            timedelta(hours=int(offset.group(3)), minutes=int(offset.group(4))) * (1 if offset.group(2) == "+" else -1)
        try:
            moment = moment.replace(tzinfo=timezone(shift)).astimezone(SITE_ZONE)
        except (OverflowError, ValueError):
            pass                                # years 1 and 9999 can leave the calendar: keep the time as written
    return moment


def site_day(value: str) -> Optional[date]:
    """The day, in the site's time zone, of a date written the site's way; None for anything else."""
    moment = site_moment(value)
    return moment.date() if moment else None


def kind_caution(key: str, value: str) -> Optional[str]:
    """A draft or weight Hugo builds with but reads as something other than what was likely meant."""
    name = key.lower()
    if value in NULLS or value.startswith("*"):
        return None
    if name == "draft" and value not in DRAFT_TRUE | DRAFT_FALSE:
        return f"draft 只认 true 或 false，现在是 {value}：Hugo 不报错，但会按自己的规则读成 true 或 false（yes、on 都算 false）"
    if name == "weight" and not WEIGHT.fullmatch(value):
        return f"weight 要写整数，现在是 {value}：Hugo 不报错，但会读成 0 或截掉小数"
    return None


def opening_line(lines: List[str]) -> Optional[int]:
    """Index of the line that opens the front matter, or None. Hugo skips blank lines (and the white space in
    front of the ---) before it, so a page that starts with an empty line still has its front matter."""
    top = next((index for index, line in enumerate(lines) if line.strip()), None)
    return top if top is not None and lines[top].strip() == "---" else None


def unquote_key(key: str) -> str:
    if key[:1] == '"':
        return re.sub(r"\\(.)", r"\1", key[1:-1])
    return key[1:-1].replace("''", "'") if key[:1] == "'" else key.strip()


def read_front_matter(lines: List[str], end: Optional[int],
                      where: Optional[Dict[str, int]] = None,
                      cascade: Optional[Dict[str, str]] = None) -> Tuple[Dict[str, str], List[Tuple[int, str]], List[Tuple[int, str]]]:
    """The top-level keys, what Hugo would refuse (faults) and what it would misread (cautions), each as (line, message).
    `where`, when given, is filled with the line each top-level key stands on, by its lower-case name.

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
    top = opening_line(lines)
    if top is None:
        return {}, [(1, "文件开头没有 front matter（第一行应为 ---）")], []
    if end is None:
        return {}, [(1, "front matter 没有结束的 ---：Hugo 会把整页当成元数据，构建不了")], []
    front: Dict[str, str] = {}
    faults: List[Tuple[int, str]] = []
    cautions: List[Tuple[int, str]] = []
    stack: List[Tuple[int, str, int, str]] = []     # open nodes above this line: (column, "key" | "item", line number, key)
    # In "- params:" a list entry and a nested mapping begin on the same line.
    seen: Dict[Tuple[int, str, int], Dict[str, int]] = {}
    folded: Dict[str, Tuple[str, int]] = {}         # top-level keys by their lower-case name: (as first written, line)
    awaiting = False            # the last top-level key has no value on its own line, so a list may follow at column 0
    opened = 0                  # line number of the key or dash just above whose value starts on the next line
    question = False            # the line just reported was "? key": the ": value" line after it is part of the same slip
    anchors: Dict[str, Optional[str]] = {}          # &name -> the value it marks (None: not a value on its own line)
    defaults: Dict[int, Dict[str, str]] = {}   # cascade mapping (or list entry) -> its defaults
    targeted: Set[int] = set()
    index = top + 1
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
            mapping = seen.setdefault(stack[-1][:3] if stack else (0, "root", 0), {})
            if key in mapping:
                faults.append((number, f"键 {key} 写了两次（第 {mapping[key]} 行已有）"))
            elif not stack and key.lower() in folded:
                # Hugo reads top-level keys without regard to case: the two are one key to it.
                cautions.append((number, f"键 {key} 和第 {folded[key.lower()][1]} 行的 {folded[key.lower()][0]} 只差大小写："
                                         "Hugo 不分大小写，把它们当成同一个键，用哪一个的值说不准。只留一个"))
            mapping[key] = number
            if not stack:
                folded.setdefault(key.lower(), (key, number))
            found, after, nested, value = value_faults(lines, index, end, raw, column, False, not line[0].isspace())
            if nested:
                # A scalar can start on the following indented line, with blank lines or comments in between.
                start = after
                while start < end and (not lines[start].strip() or lines[start].lstrip().startswith("#")):
                    start += 1
                if start < end and indent_of(lines[start]) > column:
                    continuation = lines[start].strip()
                    if not KEY.match(continuation) and not re.match(r"-(?:\s|\Z)", continuation):
                        found, after, nested, value = value_faults(lines, start, end, continuation, column, False, False)
                        if continuation.startswith("&"):
                            raw = continuation          # the anchor can accompany the scalar on either line
            anchor = re.match(r"&([^\s,\[\]{}]+)", raw)
            if anchor:
                anchors[anchor.group(1)] = None if nested or found else value
            alias = re.fullmatch(r"\*([^\s,\[\]{}]+)", value)
            if alias:                       # "lastmod: *d" is read as the value the anchor marks
                value = anchors.get(alias.group(1)) or value
            top = not stack
            # Hugo reads dates at the top level and in cascade: directly under it, under one of its list items,
            # and under its params ("cascade: params: date:", "cascade: - params: date:").
            path = ["item" if kind == "item" else "params" if name.lower() == "params" else "other" for _, kind, _, name in stack[1:]]
            # "Cascade:" and "Params:" are the same keys to Hugo. A cascade written in braces ("cascade: {date: ...}") is not read.
            under_cascade = bool(stack) and stack[0][:2] == (0, "key") and stack[0][3].lower() == "cascade" \
                and path in ([], ["item"], ["params"], ["item", "params"])
            fault = date_fault(key, value) if not found and (top or under_cascade) else None
            if under_cascade:
                group = stack[1][2] if path and path[0] == "item" else stack[0][2]
                if key.lower() in ("target", "_target") and "params" not in path:
                    targeted.add(group)
                elif key.lower() in DATE_KEYS or key.lower() == "draft":
                    # Within one cascade entry params wins regardless of declaration order.
                    entry = defaults.setdefault(group, {})
                    if "params" in path or key.lower() not in entry:
                        entry[key.lower()] = value
            faults += found + ([(number, fault)] if fault else [])
            if top:
                front[key.lower()] = value
                if where is not None:
                    where[key.lower()] = number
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
    if cascade is not None:
        # A target may come after the dates. Resolve the first matching default only at the end.
        for group, values in defaults.items():
            if group not in targeted:
                for key, value in values.items():
                    cascade.setdefault(key, value)
    return front, faults, cautions


def parse_page(rel: str, text: str) -> Page:
    lines = re.split(r"\r\n|\r|\n", text.lstrip("﻿"))
    end: Optional[int] = None
    body_start = 1
    top = opening_line(lines)
    if top is not None:
        # Only a "---" at column 0 closes the block (white space after it is allowed): an indented one is
        # text of a value, as it is to Hugo.
        end = next((index for index in range(top + 1, len(lines)) if lines[index].rstrip() == "---"), None)
        body_start = end + 2 if end is not None else 1
    # Without the closing line nothing below can be told apart from the body, so no key is read:
    # the page then fails on the missing block and on the missing title, not on body text.
    where: Dict[str, int] = {}
    cascade: Dict[str, str] = {}
    front, faults, cautions = read_front_matter(lines, end, where, cascade)
    return Page(rel, text, front, body_start, lines, faults=faults, cautions=cautions, key_lines=where, cascade=cascade)


def page_url(rel: str) -> str:
    """Site URL of a content file, the way Hugo lowercases and prettifies it (checked with hugo v0.171): a section's
    _index.md and a leaf bundle's index.md are served at their folder's address, and each space or tab in a folder
    or file name becomes a hyphen ("A  B.md": /a--b/)."""
    path = rel[:-3] if rel.endswith(".md") else rel
    if path.endswith("/_index") or path == "_index":
        path = path[: -len("_index")]
    elif path.endswith("/index"):
        path = path[: -len("index")]
    url = "/" + re.sub(r"[ \t]", "-", path.strip("/").lower())
    return url if url.endswith("/") else url + "/"


def written_url(value: str) -> str:
    """An address written in front matter ("url", an alias) as a site key: from the root, ending in "/" unless it
    names a file ("/q/x.html"), and in lower case, as every key is. Hugo itself keeps the case of such an address:
    links are compared without regard to case, so one that differs from it only in case passes here and still
    misses on a server that tells the two apart."""
    path = "/" + value.strip().lstrip("/")
    return site_key(path) if path != "/" else "/"


def own_url(rel: str, front: Optional[Dict[str, str]] = None, slugs: Optional[Dict[str, str]] = None) -> str:
    """Site URL of a page the way Hugo serves it (checked with hugo v0.171): its "url" when it has one; else its
    path, in which the "slug" of each section above it (written in that folder's _index.md, `slugs`: folder ->
    slug) replaces that folder's name and its own "slug" replaces its last segment (for index.md, its folder). AGENTS.md is /agents/ because
    Hugo lowercases paths. Without `front` and `slugs` this is page_url."""
    front = front or {}
    if front.get("url"):
        return written_url(front["url"])
    url = page_url(rel)
    parts = url.strip("/").split("/") if url != "/" else []
    folders = Path(rel).parent.parts
    for depth in range(len(folders)):
        slug = (slugs or {}).get("/".join(folders[: depth + 1]))
        if slug and depth < len(parts):
            parts[depth] = slugged(slug)
    if front.get("slug") and Path(rel).name != "_index.md" and parts:
        parts[-1] = slugged(front["slug"])
    return posixpath.normpath("/" + "/".join(parts)).rstrip("/") + "/" if parts else "/"    # slug "../x" climbs, as in Hugo


def slugged(value: str) -> str:
    """A slug as Hugo writes it into an address (compared with hugo v0.171.0 on 2026-12-11): hyphens at its two
    ends are taken off; letters, digits, combining marks, . / \\ _ + ~ @ - and %xx stay; a run of spaces becomes
    one hyphen, unless a hyphen stands next to it; everything else is dropped; letters turn lower case
    ("Fancy Name!?": fancy-name)."""
    text = value.strip("-")
    out: List[str] = []
    spaced = was_hyphen = False
    for index, char in enumerate(text):
        if char.isalpha() or char.isdecimal() or char in "./\\_+~@-" or unicodedata.category(char)[0] == "M" \
                or (char == "%" and re.match(r"[0-9A-Fa-f]{2}", text[index + 1: index + 3])):
            was_hyphen = char == "-"
            if spaced and not was_hyphen:
                out.append("-")
            spaced = False
            out.append(char)
        elif out and not was_hyphen and (char in "\t\n\v\f\r \x85\xa0" or unicodedata.category(char)[0] == "Z"):
            spaced = True
    return "".join(out).lower()


def flow_items(value: str) -> List[str]:
    """The items of a flow list written as "[a, 'b, c']", each the way YAML reads it: a comma inside quotes is
    part of its item."""
    inner = value.strip()[1:-1]
    items: List[str] = []
    start, index, opening = 0, 0, True
    while index < len(inner):
        char = inner[index]
        if char in "'\"" and opening:
            index += max(quote_end(inner[index:]), 0)
            opening = False
        elif char == ",":
            items.append(inner[start:index])
            start, opening = index + 1, True
        elif not char.isspace():
            opening = False
        index += 1
    return [front_value(item) for item in items + [inner[start:]] if item.strip()]


def front_list(page: Page, key: str) -> List[str]:
    """Top-level scalar or sequence, in flow or block form (also accepts unindented dashes)."""
    written: List[str] = []
    value = page.front.get(key, "")
    if value.startswith("["):
        written = flow_items(value)
    elif value:
        written = [value]
    else:
        inside = False
        for line in page.lines[1: max(page.body_start - 2, 1)]:
            if KEY.match(line) and not line[:1].isspace():
                inside = unquote_key(KEY.match(line).group("key")).lower() == key
            elif inside and (item := re.match(r"\s*-\s+(.*)", line)):
                value = front_value(item.group(1))
                if value:
                    written.append(value)
    return written


def site_addresses(pages: List[Page]) -> Tuple[Dict[str, str], Dict[str, Set[str]]]:
    """Each page's address (rel -> URL, see own_url) and the aliases it answers to (rel -> URLs)."""
    slugs = {posixpath.dirname(page.rel): page.front["slug"] for page in pages
             if page.name == "_index.md" and page.front.get("slug") and "/" in page.rel}
    addresses = {page.rel: own_url(page.rel, page.front, slugs) for page in pages}
    others: Dict[str, Set[str]] = {}
    for page in pages:
        parent = posixpath.dirname(addresses[page.rel].rstrip("/")) + "/"
        others[page.rel] = {written_url(alias) if alias.startswith("/") else
                            written_url(posixpath.normpath(posixpath.join(parent, alias)))
                            for alias in front_list(page, "aliases") if alias}
    return addresses, others


def site_key(target: str) -> str:
    """A link target as the key the URL sets use: no anchor or query, lower case, pages end in '/'."""
    path = target.split("#")[0].split("?")[0].lower()
    return path if path.endswith("/") or "." in Path(path).name else path + "/"


def load_pages(content: Path = CONTENT) -> List[Page]:
    """Report I/O failures without exposing local paths or abandoning the remaining pages."""
    files: List[Path] = []
    pages = []

    def failed(path: Path, error: OSError) -> None:
        if not isinstance(error, FileNotFoundError):
            pages.append(Page(path.relative_to(content).as_posix(), "", {}, 1, [], read_error=type(error).__name__))

    # Path.rglob silently ignores unreadable directories on some Python versions.
    def scan_error(error: OSError) -> None:
        failed(Path(error.filename) if error.filename else content, error)

    for root, dirs, names in os.walk(content, onerror=scan_error):
        if Path(root) == content:
            dirs[:] = [entry for entry in dirs if entry in HANDWRITTEN_DIRS]
        files.extend(Path(root) / name for name in names if name.endswith(".md") and not name.startswith("."))
    for path in sorted(files):
        rel = path.relative_to(content).as_posix()
        if rel in GENERATED_PAGES:
            continue
        try:
            raw = path.read_bytes()
        except OSError as error:
            failed(path, error)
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
    mirrored_files: Dict[str, Tuple[str, str]] = field(default_factory=dict)   # URL -> content path, original source
    overview: Optional[Callable[[], str]] = None     # the current overview, before its findings have been attached
    changes_days: int = 14
    windowed: Dict[str, str] = field(default_factory=dict)     # change-record URL -> source, on the site without being pinned
    commit_on_main: Optional[object] = None      # callable(hash) -> True | False (exists, not on a main) | None (unknown)
    today: date = field(default_factory=site_today)      # in the site's time zone, where Hugo reads a bare date
    now: Optional[datetime] = None               # the moment of the run, when publish times are judged to the second
    ignored: Optional[Callable[[List[str]], Set[str]]] = None    # repository paths -> those .gitignore keeps out
    gaps: List[str] = field(default_factory=list)                # what could not be read, and so was not checked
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


def gather_facts(code_repo: Optional[str] = None, sync_options=None) -> Facts:
    now = datetime.now(SITE_ZONE)                   # read once, so the day and the moment agree
    facts = Facts(today=now.date(), now=now)
    try:
        kb = load_script("kanban", "kanban.py")
        plan = kb.Repo(kb.ROOT)
        facts.merged_plan = merged_numbers(kb, plan, MIGRATION_BASE["plan"])

        def ignored(paths: List[str]) -> Set[str]:
            out = kb.git(kb.ROOT, "check-ignore", "-z", "--stdin",          # a tracked file is never reported
                         data="".join(path + "\0" for path in paths).encode("utf-8"))      # None: nothing is ignored
            return {path for path in (out or b"").decode("utf-8", "replace").split("\0") if path}

        facts.ignored = ignored
        mains = [(plan, found[1]) for found in [plan.ref() if plan.available else None] if found and found[0] != "HEAD"]
        # The repositories next to this one come last and one at a time: whatever is wrong with them, what this
        # repository says about itself has been read by now.
        for name in ("rebate-platform", *NATIVE_REPOS):
            try:
                code = name == "rebate-platform"
                repo = kb.Repo(code and (code_repo or os.environ.get("COULI_CODE_REPO")) or kb.sibling(name))
                if code:
                    facts.merged_code = merged_numbers(kb, repo, MIGRATION_BASE["code"])
                found = repo.ref() if repo.available else None
                if found and found[0] != "HEAD":
                    mains.append((repo, found[1]))
            except Exception as error:
                facts.gaps.append(f"读取旁边的 {name} 出错（{type(error).__name__}），没有拿它核对 PR 合并状态和基线提交")
        heads = tuple(main for _, main in mains)

        def on_main(sha: str) -> Optional[bool]:
            if (sha, heads) not in COMMIT_CACHE:            # the answer only changes when a main moves
                exists = found = False
                for repo, main in mains:
                    try:
                        if kb.git(repo.path, "cat-file", "-e", f"{sha}^{{commit}}") is None:
                            continue
                        exists = True
                        if kb.git(repo.path, "merge-base", "--is-ancestor", sha, main) is not None:
                            found = True
                            break
                    except Exception:
                        if repo is plan:
                            raise
                COMMIT_CACHE[(sha, heads)] = True if found else False if exists else None
            return COMMIT_CACHE[(sha, heads)]

        facts.commit_on_main = on_main if mains else None
    except Exception as error:
        facts.gaps.append(f"读取仓库信息出错（{type(error).__name__}），PR 合并状态和基线提交可能没有核对")
    for label, merged in (("规划仓库", facts.merged_plan), ("代码仓库", facts.merged_code)):
        if merged is None:
            facts.gaps.append(f"没有读到{label}远端主干的合并记录，页面里写成未合并的{label} PR 没有核对")
    try:
        sync = load_script("sync_oink_docs", "sync-oink-docs.py")
        opts = sync_options or sync.SyncOptions()
        specs, sections, _ = sync.collect_doc_specs(opts)
        urls = {sync.target_to_url(spec.target_rel) for spec in specs} | {sync.target_to_url(rel) for rel in sections}
        indexes = {sync.target_to_url(rel) for rel in sections} \
            | {sync.target_to_url(spec.target_rel) for spec in specs if spec.target_rel.endswith("_index.md")}
        # The selected sections already include month folders. A previous
        # archive build may have left extra indexes that will not be published.
        full = {sync.target_to_url(rel) for rel, meta in sections.items() if "LLMSFULL" in (meta.get("outputs") or [])} \
            | {sync.target_to_url(spec.target_rel) for spec in specs if "LLMSFULL" in (spec.extra_fm.get("outputs") or [])}
        facts.known_urls = {url.lower() for url in urls | indexes}
        facts.mirrored_sections = {url.lower() for url in indexes}
        facts.mirrored_files = {sync.target_to_url(rel).lower(): (rel, "") for rel in sections}
        facts.mirrored_files.update({sync.target_to_url(spec.target_rel).lower(): (spec.target_rel, spec.source_rel)
                                     for spec in specs})
        facts.full_text = {url.lower() for url in full}
        facts.changes_days = opts.changes_days
        facts.windowed = {} if opts.include_archive else {sync.target_to_url(spec.target_rel).lower(): spec.source_rel for spec in specs
                          if spec.source_rel.startswith("docs/changes/") and spec.source_rel not in sync.PINNED_ACTIVE_CHANGES}
    except Exception as error:
        facts.known_urls = None
        facts.gaps.append(f"没有列出镜像页面（{type(error).__name__}），指向规划、决策和设计分区的链接没有核对")
    return facts


# ---------------------------------------------------------------- checks

def publication_window(page: Page) -> Tuple[str, Optional[datetime], str, Optional[datetime]]:
    """Hugo resolves local cascade defaults before choosing the publication and expiry keys."""
    fields = {**page.cascade, **page.front}

    def first(keys):
        return next(((key, site_moment(fields[key])) for key in keys if fields.get(key) not in NULLS | {None}),
                    ("", None))

    key, start = first(PUBLISH_KEYS)
    if not key and "date" not in fields and not FLOW_CASCADE_DATE.match(page.front.get("cascade", "")):
        # An explicitly empty date suppresses Hugo's fallback to lastmod or modified.
        key, start = first(PUBLISH_FALLBACK)
    end_key, end = first(EXPIRY_KEYS)
    return key, start, end_key, end


def published(page: Page, facts: Facts, preview: bool) -> bool:
    """The overview must label excluded pages without offering a link to them."""
    if page.read_error or (page.draft and not preview):
        return False
    _, start, _, end = publication_window(page)
    now = facts.now or datetime.combine(facts.today, datetime.min.time(), tzinfo=SITE_ZONE)
    return (start is None or start <= now) and (end is None or now < end)


def check_front_matter(page: Page, today: Optional[date] = None, now: Optional[datetime] = None) -> List[Finding]:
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
        else:
            # The day the page shows: the theme prints .Date in the zone it was written in, so
            # "2026-12-10T23:30:00Z" shows the 10th though it is the 11th on the site's clock. The calendar day
            # as written is compared; publish and expiry below are judged on the site's clock.
            written = page.front["date"][:10]
            if written != page.dated:
                found.append(Finding("ERROR", "front-matter", page.rel, 1, f"date 写的是 {written}，文件名是 {page.dated}"))
    if now is not None:
        now = now.astimezone(SITE_ZONE)
        today = today or now.date()
    if today is not None:
        # Hugo leaves out a page whose publish time has not come or whose expiry date has passed (the site is
        # built without --buildFuture and --buildExpired), and says nothing. A publish time is judged to the
        # second when the moment of the run is known: a time later today is not built until then. Without it,
        # by the day. An expiry date is judged by the day: one of today is not let through, the page is off the
        # site from midnight, or from the time written.
        key, moment, expiry_key, expiry = publication_window(page)
        if moment and moment.date() > today:
            found.append(Finding("ERROR", "front-matter", page.rel, 1,
                                 f"{key} 是 {moment.date().isoformat()}，今天才 {today.isoformat()}：Hugo 不构建发布日期还没到的页面，"
                                 "这一页不会出现在站点里（日期写成实际写下的那天）"))
        elif moment and now is not None and moment > now:
            found.append(Finding("ERROR", "front-matter", page.rel, 1,
                                 f"{key} 是本站时间 {moment:%Y-%m-%d %H:%M:%S}，现在才 {now:%Y-%m-%d %H:%M:%S}：Hugo 不构建发布时间还没到的页面，"
                                 "到那个时间以前这一页都不在站点里（时间写成实际写下的那一刻，或者只写日期）"))
        key, day = expiry_key, expiry.date() if expiry else None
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
    """position -> (level, title) of each heading: "## title", or a line underlined with === / --- (setext).

    A setext heading is read where one line of text stands alone above the rule, at the top level. Goldmark also
    makes one of a paragraph of several lines, and of text inside a quote or a list item: those are not read, so
    a link to such a heading's derived anchor gets a reminder it does not deserve.
    """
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


def check_short(page: Page) -> List[Finding]:
    """Since 2026-12-17 a page is written only when the owner has to decide something (workflow.md §四)."""
    if not page.rel.startswith("devlog/architecture/"):
        return [Finding("ERROR", "required", page.rel, 1,
                        "评审过程和阶段报告不再写成页面（2026-12-16 起）：结论写进 PR，要负责人拍板的写到 architecture/")]
    body = list(page.body())
    heads = headings([line for _, line in body])
    found = []
    if not any(re.match(r">\s*\[!IMPORTANT\]", line) for _, line in body[:min(heads, default=len(body))]):
        found.append(Finding("ERROR", "required", page.rel, page.body_start, "开头没有 > [!IMPORTANT]：先写要负责人定什么、建议选哪个"))
    if not any(re.search(r"没验证|未验证", title) for _, title in heads.values()):
        found.append(Finding("ERROR", "required", page.rel, page.body_start, "缺「还没验证的」一节"))
    size = sum(len(bare_text(content_text(line))) for _, line in body)
    if size > SHORT_MAX:
        found.append(Finding("ERROR", "required", page.rel, page.body_start, f"正文 {size} 字，超过一屏（{SHORT_MAX} 字）：只留要拍板的内容"))
    return found


def check_required(page: Page) -> List[Finding]:
    if not page.rel.startswith(REQUIRED_DIRS) or page.name == "_index.md" or page.name in REQUIRED_EXEMPT:
        return []
    if page.dated and page.dated >= SHORT_SINCE:
        return check_short(page)
    body = list(page.body())
    written = [line for _, line in body]
    # What a section says is read without its HTML comments, which the page does not show: one over several lines
    # is blanked line by line, so every position still points at the line it came from. Where a callout ends is
    # read from the lines as written.
    lines = HIDDEN.sub(lambda match: match.group(0) if match.group(1) else re.sub(r"[^\n]", " ", match.group(0)),
                       "\n".join(written)).split("\n")
    # A heading, a table or a callout counts only where Hugo renders one: not in an HTML block (a comment over
    # several lines is one) or an indented code block, and a table only as shown_as_html finds it.
    shown_tables: List[Tuple[int, int, List[int]]] = []
    markdown = {number for number, _, inside in shown_as_html(body, tables=shown_tables) if not inside}
    heads = headings([line if number in markdown else "" for (number, _), line in zip(body, lines)])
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
            first = position + (2 if HEADING.match(written[position]) is None else 1)       # a setext rule is not content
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
            # The template's own label ("结论先行（风险分级：L2 中风险）") is not part of the count.
            if head:
                title = re.sub(r"结论先行|[（(]\s*风险分级[^（）()]*[）)]", "", head.group(1))
                if len(re.findall(r"\w", title)) < 12 or re.search(r"[?？]\s*$", title):
                    continue
            if position in heads or TABLE_RULE.match(line) and "|" in line or re.fullmatch(r"\s*<!--.*-->\s*", line):
                continue
            text = content_text(line)
            # A tag shows nothing by itself: a line of "<br>" alone is not content.
            if text and not re.fullmatch(r"\{[^}]*\}", text) and re.search(r"\w", re.sub(r"<[^<>]*>", "", text)):
                said.append(text)
        return said

    at = {number: position for position, (number, _) in enumerate(body)}
    # Preserve code spans that supply evidence, but discard cells that do not appear in the HTML.
    tables = []
    empty_rows = {}
    for header, columns, rows in shown_tables:
        said = []
        for number in rows:
            row = item_text(unquoted(lines[at[number]])[0])[0]
            visible = "|".join(row_cells(row)[1][:columns]).strip()
            if re.search(r"\w", visible):
                said.append(visible)
        if said:
            tables.append((at[header], said))
        elif rows:
            empty_rows[at[header]] = rows[0]

    def opens_quote(position: int, depth: int) -> bool:
        """Whether the quote line at `position`, `depth` quotes deep, opens its quote block: a quoted line with
        text above it at that depth or deeper, or a paragraph line that runs on from one, makes it a later line."""
        above, lazy = body[position][0] - 1, False
        while above >= page.body_start:
            inner, level = unquoted(page.lines[above - 1])
            text = inner.strip()
            if level and text:
                return level < depth or lazy and bool(BLOCK_START.match(text))
            if level and lazy or not level and (not text or BLOCK_START.match(text)):
                return True
            lazy = lazy or not level            # a paragraph line: a lazy one, if quoted text stands above it
            above -= 1
        return True

    doubts = sections(lambda title: "反向质疑" in title)
    evidence = sections(lambda title: bool(re.search(r"证据边界|已实测|已真实运行", title)))
    in_evidence = {position for first, last in evidence for position in range(first, last)}
    said = [text for span in doubts for text in content(span)]
    if not doubts:
        fail(page.body_start, "缺「反向质疑」一节（如果思路错了，最可能在哪翻车）")
    elif not said:
        fail(body[doubts[0][0] - 1][0], "「反向质疑」一节只有标题，没有内容")
    elif template and all(from_template(text, template, close=True) for text in said):
        fail(body[doubts[0][0] - 1][0], "「反向质疑」一节还是模板里的提示语：换成本次未验证的假设、最坏情况和打回信号")
    evidence_rows = [row for position, rows in tables if position in in_evidence for row in rows]
    if not evidence:
        fail(page.body_start, "缺「证据边界：已实测 vs 仅静态推断」一节")
    elif not evidence_rows:
        number = next((n for pos, n in empty_rows.items() if pos in in_evidence), body[evidence[0][0] - 1][0])
        fail(number, "「证据边界」一节没有表格：要一张分开「已真实运行」与「仅静态推断」的表，至少一行")
    elif template and all(from_template(row, template, close=False) or re.match(r"\|?\s*示例\s*[：:]", row)
                          for row in evidence_rows):
        fail(body[evidence[0][0] - 1][0], "「证据边界」的表格只有模板里的示例行：写本次真实跑过什么、哪些只是静态推断")
    # The conclusion comes first: before the first section heading, not somewhere further down. It has to say
    # something: a title that is a whole sentence, or a line of text in its quote block.
    first_section = min(heads, default=len(written))       # an empty body has no lines, though `lines` holds one ""
    # The marker opens a quote block, also one inside a quote or a list item, and "]" is not followed by ":" (a
    # link definition) or "(" (a link): what Hugo turns into an alert. A paragraph line under the quote that
    # opens no block of its own carries its last paragraph on (a lazy line) and is part of the callout.
    callouts = []
    for position in range(first_section):
        rest, depth = unquoted(item_text(lines[position])[0])
        if not depth or body[position][0] not in markdown or indentation(rest) >= 4 \
                or not re.match(r"\[!IMPORTANT\](?![:(])", rest.lstrip(" \t"), re.I) or not opens_quote(position, depth):
            continue
        end, paragraph = position + 1, True
        while end < first_section:
            line = written[end].lstrip()
            if line.startswith(">"):
                text = unquoted(line)[0].strip()
                paragraph = bool(text) and not BLOCK_START.match(text)
            elif not (paragraph and line and not BLOCK_START.match(line)):
                break
            end += 1
        callouts.append((position, end))
    concluded = [text for span in callouts for text in content(span)]
    # A code block inside the callout is shown too. Its lines are no body lines: they stand between the
    # callout's own, behind the same quote marks.
    for first, last in callouts:
        after = body[last][0] if last < len(body) else len(page.lines) + 1
        concluded += [text for number, line, state in page.walk()
                      if state == "inside" and body[first][0] < number < after and line.lstrip().startswith(">")
                      and re.search(r"\w", text := unquoted(line)[0].strip())]
    if not callouts:
        fail(page.body_start, "第一个小节标题之前没有结论提示块（> [!IMPORTANT]）")
    elif not concluded:
        fail(body[callouts[0][0]][0], "结论提示块里没有内容：把本次的结论写进去")
    elif template and all(from_template(text, template, close=True) for text in concluded):
        fail(body[callouts[0][0]][0], "结论提示块还是模板里的提示语：换成本次的结论")
    if not any(position not in in_evidence for position, _ in tables):
        number = next((n for pos, n in empty_rows.items() if pos not in in_evidence), page.body_start)
        fail(number, "没有对比表（「证据边界」一节里的那张不算）")
    # Hugo splits at an ASCII space or the start of attributes, not arbitrary whitespace.
    diagrams = [block for _, info, block in page.fences() if re.match(r"mermaid(?:[ {]|$)", info)]
    if not any("".join(block).strip() for block in diagrams):
        fail(page.body_start, "没有 Mermaid 图" if not diagrams else "Mermaid 图是空的")
    return found


def follow_up_lines(page: Page) -> Set[int]:
    """Only the first visible block can update a frozen page. Include the alert title and
    lazy paragraph continuations, which Goldmark keeps even when their ">" is omitted."""
    body = "\n".join(page.lines[page.body_start - 1:])
    visible = HIDDEN.sub(lambda match: "\n" * match.group(0).count("\n"), body)
    first = next((n for n, line in enumerate(visible.split("\n"), page.body_start)
                  if line.strip() and not LINK_DEFINITION.fullmatch(line)), None)
    markdown = dict(page.markdown)

    def is_note(number: int) -> bool:
        if not FOLLOW_UP.match(markdown.get(number, "")):
            return False
        # An underline turns the title into a heading inside a plain quote.
        below, depth = unquoted(markdown.get(number + 1, ""))
        return not (depth == 1 and SETEXT_RULE.fullmatch(below))

    if first is None or not is_note(first):
        return set()
    numbers = set()
    # A later update cannot replace the opening one. When both are present, check both.
    for start in markdown:
        if start in numbers or not is_note(start):
            continue
        paragraph = False
        for number in range(start, len(page.lines) + 1):
            inner, depth = unquoted(page.lines[number - 1])
            if depth:
                text = item_text(inner)[0].strip()
                paragraph = bool(text and markdown.get(number) and not BLOCK_START.match(text))
            elif not paragraph or not inner.strip() or BLOCK_START.match(inner.lstrip()) or number not in markdown:
                break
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
    clause normally concerns a different subject. An explicit "this PR" can switch the subject
    back from an earlier patch. "#1150 改了合并脚本，尚未合并" is not cut: the merge verb there is a noun.
    """
    depth = 0
    for index, char in enumerate(text):
        depth += (char in "（(") - (char in "）)")
        if char in "，," and depth <= 0:
            spoken = re.sub(r"「[^」]*」|“[^”]*”|\"[^\"]*\"", "", text[:index])      # a quoted term is not a verb
            if not (MERGED.search(spoken) or HAPPENED.search(spoken)):
                return text
            current = CURRENT_PR.match(text, index + 1)
            if current:
                rest = text[current.end():]
                pending = waiting_word(rest, PENDING_REACH)
                if pending and CLAIM_LEAD.fullmatch(rest[:pending.start()]) \
                        and not re.match(r"\s*的(?:是|部分|内容|改动)", rest[pending.end():]):
                    return rest
            return text[:index]
    return text


def without_emphasis(line: str) -> str:
    """`line` the way its status words read: paired emphasis marks taken off, nested ones too, and struck-out text
    dropped with what it said (see EMPHASIS, STRUCK). Code spans stay as written, inside emphasis as well:
    "**#48（`B3_03k`）在途**" reads "#48（`B3_03k`）在途"."""
    held: List[str] = []
    pieces: List[str] = []
    start = 0
    # The marks are two characters the line does not hold, so text that looks like a mark stays text.
    free = (chr(code) for code in range(0xE000, 0x110000) if chr(code) not in line)
    opening, closing = next(free), next(free)
    for begin, end in code_spans(line):             # each code span waits behind a mark no pattern can pair up
        pieces += [line[start:begin], "%s%d%s" % (opening, len(held), closing)]
        held.append(line[begin:end])
        start = end
    text = "".join(pieces) + line[start:]
    while True:
        plain = text
        for pattern in EMPHASIS:
            plain = pattern.sub(r"\1", plain)
        if plain == text:
            break
        text = plain
    text = STRUCK.sub("", text)
    return re.sub(opening + r"(\d+)" + closing, lambda mark: held[int(mark.group(1))], text)


def pr_text(line: str, masked: str) -> str:
    """A code-formatted number may be a real reference. An entire example inside one span
    supplies neither a number nor a status. Respect hidden comments, cells and multi-line spans."""
    parts = []
    pos = 0
    # Use the paragraph's mask. The end of a multi-line span must never pair with
    # the start of a different span further along this line.
    for run in re.finditer("·+", masked):
        for left, right in code_spans(line[run.start():run.end()]):
            start, end = run.start() + left, run.start() + right
            parts.append(masked[pos:start])
            code = line[start:end].strip("`").strip()
            if PR_REF.search(code):
                # A label can include the repository, a task or several numbers. It
                # becomes an example only if its status is also inside the code span.
                label = without_emphasis(code)
                parts.append(" " if PENDING.search(label) or MERGED.search(label) else label)
            else:
                parts.append(line[start:end])
            pos = end
    return without_emphasis("".join(parts) + masked[pos:])


def pr_claims(line: str, *, rendered: bool = False) -> List[Tuple[int, str]]:
    """What a line says about each '#N' on it: 'pending', 'merged' or '' (nothing either way).

    Read per number, the way a person does: the words right after a number are about it
    ("#48 已于 12-03 合并，#1150 仍在途"), a status word right before one is about it too
    ("待合并的 #1150"), and a bare list shares the words that follow its last item
    ("#1148、#1151、#1153 只差标签"). A table row that names a single pull request is read whole.
    """
    if not rendered:
        line = pr_text(line, inline_text(line))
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
    if unquoted(line)[0].lstrip().startswith("|") and len(refs) == 1 and claims[0][1] == "" \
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
    for number, masked, html in page.visible:
        line = page.lines[number - 1]
        if not masked or "#" not in line or (noted and number not in noted):
            continue
        # Raw HTML shows the text between tags. Backticks there are ordinary characters.
        prose = HTML_TAG.sub(" ", masked) if html else pr_text(line, masked)
        in_note = number in noted
        seen = set()
        for pr, status in pr_claims(prose, rendered=True):
            label, merged = pr_repo(masked if html else prose, pr, facts)
            if status == "pending" and merged is not None and pr in merged and pr not in seen:
                seen.add(pr)
                own = label == "规划仓库"         # what another repository shows must not decide the exit code
                found.append(Finding(
                    "ERROR" if own and (in_note or not frozen) else "WARN", "pending-pr", page.rel, number,
                    f"写着 #{pr} 还没合并，但它已合并进{label}远端主干"
                    + ("：这一条在「后续进展」里，改成现状并更新「截至」日期" if in_note
                       else "：在文首补一段「后续进展」" if frozen else "：把这一处改成现状")
                    + ("" if own else "（对照旁边的代码仓库得出，只作提示）")))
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
                                     f"基线提交 {sha} 不在任何远端主干上，读者核对不到；换成远端主干上的提交"
                                     "（对照规划仓库和旁边读得到的代码、原生仓库得出，只作提示）"))
            elif state is None:
                found.append(Finding("WARN", "commit", page.rel, number, f"规划仓库和旁边读得到的代码、原生仓库里都找不到提交 {sha}（只作提示）"))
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


def block_attribute_target(lines: List[str], at: int, depth: int) -> bool:
    """Whether a standalone attribute line can attach to the preceding block.

    In a tight list Hugo writes the first paragraph directly into the item, with
    no paragraph element to receive an id. A blank separating items or an item's
    own blocks makes it loose. A nested quote or table supplies its own element.
    """
    if not at or not lines[at - 1].strip():
        return False
    for start in range(at - 1, -1, -1):
        inner, level = unquoted(lines[start])
        text = inner.strip()
        if not text or level > depth or "|" in text and DELIMITER_ROW.match(text):
            break
        if HEADING.match(text):
            return start != at - 1
        if mark := LIST_MARK.match(text):
            if level != depth or text[mark.end():].startswith(">"):
                break
            width = indentation(inner)
            column = item_text(inner)[1]
            # A sibling on either side, or another block within this item.
            for edge, step in ((start, -1), (at, 1)):
                pos = edge + step
                while 0 <= pos < len(lines) and not lines[pos].strip():
                    pos += step
                if pos == edge + step or not 0 <= pos < len(lines):
                    continue
                other, other_depth = unquoted(lines[pos], depth)
                if other_depth != depth:
                    continue
                if step == 1 and indentation(other) >= column:
                    return True
                sibling = LIST_MARK.match(other.lstrip())
                if sibling and indentation(other) == width and sibling.group(1)[-1] == mark.group(1)[-1]:
                    return True
            return False
        if BLOCK_START.match(text):
            break
    return True


def heading_ids(page: Page) -> Set[str]:
    """Anchors a page answers to: the ones written as {#id}, and the ids Hugo derives for other headings.

    Hugo's rule for a heading without an id: lower case, spaces and hyphens become hyphens, letters,
    digits and underscores stay (Chinese included), everything else is dropped; a repeat gets -1, -2 …
    """
    lines = [line for _, line in page.markdown]
    ids = set()
    for position, line in enumerate(lines):
        if "{" in line and "#" in line:
            inner, depth = unquoted(line)
            match = ANCHOR.fullmatch(inner.strip())
            if match and block_attribute_target(lines, position, depth):
                ids.add(match.group(1))
    counts: Dict[str, int] = {}
    for position, (_, title) in sorted(headings(lines).items()):
        # A setext heading ("First steps" over "---") carries its {#id} at the end of its text line, as "## " does.
        head = HEADING.match(lines[position]) or HEADING.match("# " + title.strip())
        written = re.search(r"#([^\s}.#]+)", head.group(3) or "")       # {#id}, {#id .class}: the id is given
        if written:
            ids.add(written.group(1))
            continue
        # The heading itself renders inline code as text. Restore that text only after
        # locating the real heading and its optional attributes in the masked line.
        original = page.lines[page.markdown[position][0] - 1]
        if not HEADING.match(lines[position]):
            original = "# " + original.strip()
        text = HIDDEN.sub("", original[head.start(2):head.end(2)])
        text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)       # a link keeps its text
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
    anchors: Dict[str, Optional[Set[str]]]    # URL -> heading ids, None for an unverified copy
    sections: Set[str]                  # section indexes (they also build index.xml)
    full_text: Set[str]                 # sections that build llms-full.txt
    drafts: Set[str]                    # hand-written pages marked draft: true
    mirrored_known: bool                # False: the mirrored sections could not be listed, so links into them are not judged
    changes_days: int = 14
    windowed: Dict[str, str] = field(default_factory=dict)
    addresses: Dict[str, str] = field(default_factory=dict)     # hand-written page (its path) -> its address
    aliases: Set[str] = field(default_factory=set)              # addresses that only redirect to a page
    formats: Dict[str, Set[str]] = field(default_factory=dict)  # per-page output overrides
    generated: Dict[str, Tuple[str, str]] = field(default_factory=dict)
    overview: Optional[Callable[[], str]] = None
    assets: Set[str] = field(default_factory=set)
    ignored: Optional[Callable[[List[str]], Set[str]]] = None

    def local_only(self, paths: Iterable[str]) -> Set[str]:
        """Those of the addresses that only a file kept out of the repository could answer. The synced pictures
        are ignored too, but every sync makes them again from tracked files."""
        wanted: Dict[str, str] = {}             # repository path -> the address it would answer
        for path in paths:
            if not path.startswith("/") or path.startswith("/synced-assets/") or site_key(path) in self.generated:
                continue
            wanted["site/static" + path] = path
            if "." not in posixpath.basename(path):     # a page, or a folder: git needs the slash to see one that is not here
                wanted["site/static" + path.rstrip("/") + "/"] = path
                wanted["site/content" + path.rstrip("/") + ".md"] = path
        return {wanted[found] for found in self.ignored(sorted(wanted)) if found in wanted} \
            if wanted and self.ignored else set()

    @cached_property
    def source_keys(self) -> Dict[str, str]:
        return {rel.lower(): url for rel, url in self.addresses.items()}

    def format_enabled(self, url: str, name: str) -> bool:
        if url in self.formats:
            return name in self.formats[url]
        if name in ("llms", "navjson"):
            return url == "/"
        if name in ("rss", "print"):
            return url in self.sections
        if name == "llmsfull":
            return url in self.full_text
        return url in self.urls and url not in self.aliases

    def resolve(self, page: Page, here: str, bare: str) -> str:
        if not bare:
            return here
        # Hugo looks up a content key relative to the source file, before slugs or a custom permalink.
        # /x, /x/index.html and x.md can all identify the same page.
        # A relative name can also identify content at the site root. Parent traversals are
        # relative to this file only. Output names such as index.xml must never resolve to a page.
        local = posixpath.dirname("/" + page.rel)
        bases = (local,) if bare.startswith(("/", "../")) or local == "/" else (local, "/")
        for base in bases:
            rel = posixpath.normpath(posixpath.join(base, bare)).lstrip("/").lower()
            stem, ext = posixpath.splitext(rel)
            if ext in ("", ".html", ".md"):
                if posixpath.basename(stem) in ("index", "_index"):
                    stem = posixpath.dirname(stem)
                for name in (stem + ".md", posixpath.join(stem, "_index.md"), posixpath.join(stem, "index.md")):
                    if name in self.source_keys:
                        return self.source_keys[name]
            if "/" + rel in self.assets:
                return "/" + rel
        # In the browser the base of /x/note.html is /x/, and the base of /x/note/ is /x/note/.
        path = posixpath.normpath(posixpath.join(posixpath.dirname(here), bare))
        if bare.endswith("/") and path != "/":
            path += "/"
        folder, name = posixpath.split(path)
        owner = folder.rstrip("/").lower() + "/"
        # Unresolved links use the files published at that address. An alias has only HTML.
        if owner in self.urls and (name.lower() == "index.html" or
                                   (name.lower() == "index.md" and self.format_enabled(owner, "markdown"))):
            return owner
        return path

    def check_anchor(self, url: str, anchor: str) -> Optional[str]:
        """Only load generated bodies that an actual link cites, once per run."""
        if url not in self.anchors and url in self.generated:
            rel, source = self.generated[url]
            self.anchors[url] = None
            try:
                text = self.overview() if self.overview and rel == "devlog/lanes.md" else (CONTENT / rel).read_text(encoding="utf-8")
                page = parse_page(rel, text)
                if source:
                    sync = load_script("sync_oink_docs", "sync-oink-docs.py")
                    digest = sync.source_digest((REPO_ROOT / source).read_text(encoding="utf-8"))
                    if page.front.get("source_path") != source or page.front.get("source_sha256") != digest:
                        return "镜像版本与来源不符，无法核对锚点"
                self.anchors[url] = heading_ids(page)
            except (OSError, UnicodeError):
                pass
        if url in self.anchors:
            ids = self.anchors[url]
            if ids is None:
                return "没有可验证的生成页，无法核对锚点"
            if anchor not in ids:
                return "目标页没有这个锚点"
        return None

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
            return parent == "/" and self.format_enabled(parent, "llms" if name == "llms.txt" else "navjson")
        if name == "llms-full.txt":
            return parent in self.sections and self.format_enabled(parent, "llmsfull")
        return self.format_enabled(parent, "markdown" if name == "index.md" else "rss")


def check_links(page: Page, site: Site) -> List[Finding]:
    found = []
    files: List[Tuple[int, str, str, bool]] = []        # (line, link as written, address, whether this checkout has it)
    here = site.addresses.get(page.rel) or own_url(page.rel, page.front)
    for number, masked in page.markdown:
        if "](" not in masked:
            continue
        # Read angle-bracket destinations and titles from the original line. Only the
        # Markdown delimiter needs to be visible in the mask, including in a table.
        for delimiter in re.finditer(r"\]\(", masked):
            link = LINK.match(page.lines[number - 1], delimiter.start())
            if not link:
                continue
            written = link.group(1) if link.group(1) is not None else link.group(2)
            if not written or EXTERNAL.match(written):
                continue
            bare = unquote(written.split("#")[0].split("?")[0])    # "%E4%B8%AD" is what a browser asks for as "中"
            path = site.resolve(page, here, bare)
            anchor = unquote(written.partition("#")[2])
            key = site_key(path)
            if posixpath.basename(path.lower()) in BUILT_NAMES:
                if site.built(path) is False:
                    found.append(Finding("ERROR", "link", page.rel, number, f"链接指向站点不会生成的文件：{written}"))
                    continue
                # A file built for a draft page leaves the production build with the page.
                owner = site_key(posixpath.dirname(path))
                if owner in site.drafts and not page.draft and owner != here:
                    found.append(Finding("WARN", "link", page.rel, number, draft_message(written)))
                if owner in site.windowed and not page.dated:
                    found.append(Finding("WARN", "link", page.rel, number, windowed_message(written, site.changes_days)))
                continue
            if key not in site.urls:
                if not site.mirrored_known and site.mirrored(key):
                    continue
                files.append((number, written, path, False))
                continue
            if not site.mirrored(key):
                files.append((number, written, path, True))
            if anchor and (problem := site.check_anchor(key, anchor)):
                found.append(Finding("WARN", "link", page.rel, number, f"{problem}：{written}"))
            if key in site.drafts and not page.draft and key != here:
                found.append(Finding("WARN", "link", page.rel, number, draft_message(written)))
            if key in site.windowed and not page.dated:
                found.append(Finding("WARN", "link", page.rel, number, windowed_message(written, site.changes_days)))
    local = site.local_only({path for _, _, path, _ in files})
    # A page that is itself kept out of the repository is only read on this machine: the files that stay here
    # with it are fair targets, but one that is missing here is missing everywhere.
    if local and site.ignored(["site/content/" + page.rel]):
        local = set()
    found += [Finding("ERROR", "link", page.rel, number, f"站内链接指向不存在的页面：{written}")
              for number, written, path, here_too in files if not here_too and path not in local]
    kept = [(number, written) for number, written, path, _ in files if path in local]
    if kept:
        found.append(Finding("WARN" if page.draft else "ERROR", "local-only", page.rel, kept[0][0],
                             f"有 {len(kept)} 处链接指向只留本机、不进仓库的文件，别的检出和公开仓库里打不开"
                             + ("，定稿前要换掉" if page.draft else "") + f"；第一处：{kept[0][1]}"))
    return found


def draft_message(written: str) -> str:
    return f"链接指向草稿页 {written}：正式构建（--build）不含草稿，这条链接在那里打不开；目标定稿后去掉它的 draft"


def windowed_message(written: str, days: int) -> str:
    return (f"常驻页面链到变更记录 {written}：这份记录过了 {days} 天窗口、又没有带日期的页面链着时就不在站里了，"
            "改链现行规则所在的页面，或把它加进 sync-oink-docs.py 的置顶名单")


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


def without_indented_code(lines: Iterable[Tuple[int, str]], held: Optional[Dict[int, int]] = None) -> List[Tuple[int, str]]:
    """`lines` without the indented code blocks. Blank lines stay, as "": they are where paragraphs end.

    A line is code when it stands four columns or more inside what holds it (the page, a quote, the text of a list
    item) and the line above is not a paragraph it could carry on: a blank line, a heading, a rule, or more code.
    `held`, when given, is filled with the column at which what holds each kept line starts, by line number
    (inside its quote: 0, or where the text of the innermost open list item starts).
    """
    kept: List[Tuple[int, str]] = []
    # Only the paragraph immediately above can continue. Outer list columns, on
    # the other hand, can survive a nested quote and any number of blank lines.
    lists: Dict[int, List[int]] = {}
    paragraph = False
    last, above = None, 0
    for number, line in lines:
        if last is not None and number != last + 1:
            kept.append((last + 1, ""))                 # a fenced block stood in between
            paragraph = False
        last = number
        if not line.strip():
            kept.append((number, ""))
            paragraph, above = False, 0            # a blank line ends every quote
            lists = {0: lists.get(0, [])}
            continue
        inner, depth = unquoted(line, lists=lists)
        rest = inner.lstrip(" \t")
        if depth < above and paragraph and rest and not BLOCK_START.match(rest):
            kept.append((number, line))                 # a lazy line: it carries on the paragraph inside the quote
            continue
        if depth < above:
            lists = {level: items for level, items in lists.items() if level <= depth}
        paragraph = paragraph and depth == above
        items = lists.setdefault(depth, [])
        above = depth
        if not rest:
            kept.append((number, line))                 # nothing but quote marks: a blank line inside the quote
            paragraph = False
            continue
        width = indentation(inner)
        if not paragraph or BLOCK_START.match(rest):
            while items and width < items[-1]:
                items.pop()
        if width >= (items[-1] if items else 0) + 4 and not paragraph:
            continue
        paragraph = not BREAK.match(rest)
        if paragraph and (mark := LIST_MARK.match(rest)):
            marker_end = width + len(mark.group(1))
            gap = indentation(mark.group(2), marker_end)
            items.append(marker_end + (gap if 1 <= gap <= 4 else 1))
            if gap > 4:
                paragraph = False
                continue
        kept.append((number, line))
        if held is not None:
            held[number] = items[-1] if items else 0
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


def code_spans(text: str) -> List[Tuple[int, int]]:
    """Where the code spans of one run of inline text stand, each from its first backtick to past its last.

    A code span opens at a run of backticks, the first of which a backslash may turn into text, and closes at the
    next run of the same length; a run that nothing closes is text.
    """
    runs = [(match.start(), match.end()) for match in re.finditer(r"`+", text)]
    spans: List[Tuple[int, int]] = []
    index = 0
    while index < len(runs):
        start, end = runs[index]
        if (start - len(text[:start].rstrip("\\"))) % 2:
            start += 1                                  # "\`": a backtick as text
        closer = next((later for later in range(index + 1, len(runs)) if runs[later][1] - runs[later][0] == end - start), None)
        if start == end or closer is None:
            index += 1
            continue
        spans.append((start, runs[closer][1]))
        index = closer + 1
    return spans


def inline_text(text: str) -> str:
    """`text`, one run of inline text, with everything that is shown as written taken out: code spans (see
    code_spans) are filled with a mark, so what stands after one is still seen to follow text, link targets in
    angle brackets and link titles with spaces. Line breaks stay where they are."""
    out = list(text)
    for start, end in code_spans(text):
        for at in range(start, end):
            if out[at] != "\n":
                out[at] = "·"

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


def table_start(lines: List[str], base: Optional[int] = None) -> Optional[Tuple[int, int]]:
    """Where the table in a paragraph starts (the index of its header row) and how many columns it has; None
    where the paragraph holds no table. A header that opens a list item ("- | a | b |") is read without the
    item's marker.

    A row of dashes that stands four or more columns inside what holds the paragraph is text, not a delimiter
    row. `base` is the column at which that holder starts (see without_indented_code); without it the start of
    the paragraph's own first line stands in. A line left of the holder carries the paragraph on from the margin.
    """
    first, column = item_text(unquoted(lines[0])[0])
    base = max(base, column) if base is not None else column or indentation(first)
    for index in range(1, len(lines)):
        inner = unquoted(lines[index])[0]
        below, width = inner.strip(), indentation(inner)
        if DELIMITER_ROW.match(below) and re.search(r"[|:]", below) and (width - base if width >= base else width) < 4:
            columns = len(row_cells(below)[1])
            header = item_text(unquoted(lines[index - 1])[0])[0]
            return (index - 1, columns) if len(row_cells(header)[1]) <= columns else None
    return None


def row_text(line: str, columns: int) -> str:
    """A table row with what is shown as written taken out of each cell (a code span ends with its cell) and
    the cells beyond the last column, which are not shown at all, emptied. Quote marks and a list item's marker
    in front of it are kept as they are."""
    inner = item_text(unquoted(line)[0])[0]
    opened, cells, closed = row_cells(inner)
    cells = [inline_text(cell) for cell in cells[:columns]] + [" " * len(cell) for cell in cells[columns:]]
    # row_cells strips both margins. Put the masked cells back at their original offsets.
    start = len(line) - len(inner.lstrip())
    masked = "|" * opened + "|".join(cells) + "|" * closed
    return line[:start] + masked + line[start + len(masked):]


def shown_as_html(lines: Iterable[Tuple[int, str]],
                  dropped: Optional[List[Tuple[int, int, int]]] = None,
                  tables: Optional[List[Tuple[int, int, List[int]]]] = None) -> List[Tuple[int, str, bool]]:
    """The lines with everything a browser shows as written, or not at all, taken out: what is left in angle
    brackets is what it reads as an HTML tag. With each line, whether it stands inside an HTML block.

    `lines` are (number, text) of the lines outside fenced code blocks. Taken out: indented code blocks, code
    spans (one may run over a line break inside a paragraph, never from one table cell into the next), link
    targets written in angle brackets, link titles, table cells beyond the last column, HTML comments, and the
    inside of a closed <svg>, <math>, <script> or <style>. Inside an HTML block nothing is taken out but those
    last two: Markdown is not read there.

    With `dropped`, each table row below the delimiter row that has text in cells beyond the last column is
    added to it as (line number, cells written, columns): the page does not show that text (see dropped_cells).
    With `tables`, record the header line number, visible column count and data line numbers.
    """
    held: Dict[int, int] = {}
    kept = without_indented_code(lines, held)
    shown: List[Tuple[int, str]] = []
    inside: Set[int] = set()                        # the numbers of the lines of HTML blocks
    block: List[Tuple[int, str]] = []               # the lines of one paragraph: read as one run of text, or as a table
    tail: Tuple[str, int] = ("", 0)                 # the last line of `block` without quote marks and indentation, and its quote depth
    html: Optional[Tuple[str, int]] = None          # inside an HTML block: what ends it ("" = a blank line), and its quote depth

    def flush() -> None:
        if block:
            texts = [line for _, line in block]
            table = table_start(texts, held.get(block[0][0]))
            head = len(texts) if table is None else table[0]
            out = inline_text("\n".join(texts[:head])).split("\n") if head else []
            out += [row_text(line, table[1]) for line in texts[head:]] if table is not None else []
            if table is not None and dropped is not None:
                for number, line in block[head + 2:]:
                    cells = row_cells(item_text(unquoted(line)[0])[0])[1]
                    if len(cells) > table[1] and any(cell.strip() for cell in cells[table[1]:]):
                        dropped.append((number, len(cells), table[1]))
            if table is not None and tables is not None:
                tables.append((block[head][0], table[1], [number for number, _ in block[head + 2:]]))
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


def dropped_cells(lines: Iterable[Tuple[int, str]]) -> List[Tuple[int, int, int]]:
    """(line number, cells written, columns) of each table row with text in cells beyond its table's last
    column, which Hugo leaves out of the page. Tables are read the way shown_as_html reads them (it is what
    finds these rows): not in a fenced or an indented code block, also in a quote or a list item, with or
    without the outer pipes. `lines` are (number, text) of the lines outside fenced code blocks."""
    found: List[Tuple[int, int, int]] = []
    shown_as_html(lines, found)
    return found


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
    lines; its header, and a comment after a plain or a quoted value, are no part of the text.

    The key is the one read_front_matter found at the top level, in any case and quoted or not: a line that
    merely looks like it inside another key's value is not it. A list or a map is no text, and an alias is read
    as the value its anchor marks, on the line of the key.
    """
    start = page.key_lines.get("description")
    pair = KEY.match(page.lines[start - 1]) if start else None
    if not pair:
        return []
    value = PROPERTIES.sub("", (pair.group("value") or "").strip(), count=1)
    if value[:1] in ("[", "{"):
        return []
    if re.fullmatch(r"\*[^\s,\[\]{}]+(?:\s+#.*)?", value):
        return [(start, page.front.get("description", ""))]
    # A comment ends a plain value, on its first line or on a line it runs on to, and a quoted value ends at its
    # closing quote: what follows either is no part of the text. In a block scalar a "#" is text.
    kind = "block" if BLOCK_HEADER.fullmatch(value) else "quoted" if value[:1] in ("'", '"') else "plain"
    quoted = value                  # a quoted value so far, to find its closing quote over the lines
    done = False                    # the value has ended: the lines below are no text of it
    if kind == "block":
        value = ""
    elif kind == "quoted":
        end = quote_end(value)
        value, done = (value[: end + 1], True) if end > 0 else (value, False)
    else:
        cut = re.split(r"\s+#", " " + value, maxsplit=1)
        value, done = cut[0], len(cut) > 1 and bool(cut[0].strip())
    found = [(start, value)]
    margin: Optional[int] = None
    for number in range(start + 1, page.body_start - 1):
        line = page.lines[number - 1]
        if done or line.strip() and line[:1] not in (" ", "\t"):
            break
        if kind == "plain" and line.lstrip(" \t").startswith("#"):
            break
        if kind == "plain":
            cut = re.split(r"\s+#", line, maxsplit=1)
            line, done = cut[0], len(cut) > 1
        elif kind == "quoted":
            quoted += "\n" + line
            end = quote_end(quoted)
            if end > 0:
                line, done = line[: len(line) - (len(quoted) - end - 1)], True
        indent = len(line) - len(line.lstrip(" \t"))
        if margin is None and line.strip():
            margin = indent
        found.append((number, line[min(margin or 0, indent):]))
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
    as code, so nothing there is checked. A quote or list can end its own fence earlier."""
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
        for match in ADDRESS6.finditer(line):
            try:
                ipaddress.IPv6Address(match.group(0))
            except ValueError:
                continue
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
    address, also = site_addresses(pages)
    own = set(address.values()) | {"/"} | {page_url(rel) for rel in GENERATED_PAGES}
    redirects = {url for page in pages for url in also[page.rel]} - own
    own |= redirects
    statics = {"/" + path.relative_to(STATIC).as_posix().lower() for path in STATIC.rglob("*") if path.is_file()} \
        if STATIC.is_dir() else set()
    # The Markdown link hook publishes a referenced theme resource at its path below assets/.
    asset_root = REPO_ROOT / "site/assets"
    assets = {"/" + path.relative_to(asset_root).as_posix().lower() for path in asset_root.rglob("*") if path.is_file()}
    formats = {address[page.rel]: {name.lower() for name in names}
               for page in pages if "outputs" in page.front and (names := front_list(page, "outputs"))}
    # OINK only emits LLMSFULL for top-level sections.
    for page in pages:
        if page.name != "_index.md" or len(Path(page.rel).parts) != 2:
            formats.get(address[page.rel], set()).discard("llmsfull")
    generated = {**facts.mirrored_files, **{page_url(rel): (rel, "") for rel in GENERATED_PAGES}}
    source_urls = {rel: url for url, (rel, _) in generated.items()}
    home = {"/"}
    site = Site(
        urls=own | statics | assets | (facts.known_urls or set()), assets=assets,
        anchors={address[page.rel]: heading_ids(page) for page in pages if not page.read_error},
        sections={address[page.rel] for page in pages if page.name == "_index.md"} - home | facts.mirrored_sections,
        full_text=facts.full_text,
        drafts={url for page in pages if page.draft for url in {address[page.rel]} | also[page.rel]},
        mirrored_known=facts.known_urls is not None,
        changes_days=facts.changes_days, windowed=facts.windowed,
        addresses={**address, **source_urls}, aliases=redirects, formats=formats,
        generated=generated, overview=facts.overview, ignored=facts.ignored,
    )
    for url in site.sections | set(formats):
        if site.format_enabled(url, "print"):
            site.urls.add("/_print" + url)
    found: List[Finding] = [Finding("WARN", "unchecked", "（没有核对）", 0, text) for text in facts.gaps]
    for page in pages:
        if page.read_error:
            found.append(Finding("ERROR", "read", page.rel, 1,
                                 f"无法读取文件或目录（{page.read_error}），此处未完成检查"))
            continue
        for check, arguments in ((check_front_matter, (facts.today, facts.now)), (check_status, (site.urls, facts)),
                                 (check_required, ()), (check_pending_prs, (facts,)), (check_commits, (facts,)),
                                 (check_draft_age, (facts,)), (check_links, (site,)), (check_fields, ()),
                                 (check_raw_html, ()), (check_fences, ()), (check_redline, ())):
            # A check that breaks on one page must neither stop the lint nor let that page pass unchecked.
            try:
                found += check(page, *arguments)
            except Exception as error:      # noqa: BLE001 - any slip of the lint itself is reported, not raised
                found.append(Finding("ERROR", "lint", page.rel, 1,
                                     f"检查 {check.__name__} 在这一页出错（{type(error).__name__}），这一项没有查完："
                                     "其余检查照常进行；请把这一页和这条报错交给维护 scripts/check-devlog.py 的人"))
    return sorted(dict.fromkeys(found), key=lambda item: (item.path, item.line, item.check, item.message))


def report(found: List[Finding]) -> List[str]:
    lines = [f"[devlog] {item.level}: {item.path}:{item.line} [{item.check}] {item.message}" for item in found]
    errors = sum(item.level == "ERROR" for item in found)
    lines.append(f"[devlog] {'FAIL' if errors else 'OK'}: {errors} 个错误，{len(found) - errors} 个提醒")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="把结果打印成 JSON")
    parser.add_argument("--code-repo", metavar="目录", help="代码仓库 rebate-platform 的路径（默认取同级目录，或 COULI_CODE_REPO）；对照它得出的只作提醒，不影响退出码")
    args = parser.parse_args()
    found = run(facts=gather_facts(args.code_repo))
    if args.json:
        print(json.dumps([asdict(item) for item in found], ensure_ascii=False, indent=1))
    else:
        print("\n".join(report(found)))
    return 1 if any(item.level == "ERROR" for item in found) else 0


if __name__ == "__main__":
    sys.exit(main())
