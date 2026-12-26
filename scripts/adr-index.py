#!/usr/bin/env python3
"""Build and check the ADR index (docs/adr/README.md) from the header of each ADR.

Every ADR (docs/adr/NNNN-标题.md) starts with a list of fields: 状态, 日期, 维度, 标签, 摘要,
取代, 被取代 (相关 and 补记 are optional). This script reads those fields and the optional
「演进」table, checks them, and rewrites the part of docs/adr/README.md between the two
markers: the index by number, by dimension, by date, by status, by tag, and the
supersede graph. The text outside the markers is hand-written and left alone.

Usage (from the repository root):
  python3 scripts/adr-index.py           # rewrite the generated part of docs/adr/README.md
  python3 scripts/adr-index.py --check   # change nothing; exit 1 on a bad header or a stale index
  python3 scripts/adr-index.py --json    # print the parsed records as JSON
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
ADR_DIR = REPO_ROOT / "docs" / "adr"
INDEX_NAME = "README.md"
START_MARK = "<!-- adr-index:start（以下到 adr-index:end 由 scripts/adr-index.py 生成，不要手改） -->"
END_MARK = "<!-- adr-index:end -->"

STATUSES: Tuple[str, ...] = ("提议中", "已采纳", "已被取代", "已作废")

# One ADR belongs to exactly one dimension; the order here is the order on the page.
DIMENSIONS: Dict[str, str] = {
    "技术栈与数据": "语言、框架、版本线，数据库、缓存、队列的选型与设计规则",
    "系统架构与资金路径": "整体架构取向、后端模块与进程划分，记账、并发与幂等的做法",
    "契约与数据模型": "接口契约、代码生成、形状与取值由谁管",
    "客户端与前端": "三端原生、H5、后台的分工，设计令牌与组件",
    "外部平台接入": "联盟、推送等第三方平台的接入路径与能力验证",
    "AI 与 Agent": "模型接入、Agent 服务的结构与存储",
    "安全与密钥": "密钥、仓库公开边界、后台访问控制",
    "部署与运维": "环境、拓扑、托管、监控与基础设施组件",
    "测试与验证": "测试标准、CI、验收方式",
    "协作与文档": "谁实现谁评审、合并规则、文档体系与文档站",
}

REQUIRED = ("状态", "日期", "维度", "标签", "摘要", "取代", "被取代")
FIELD = re.compile(r"^- ([^：:\s]{1,6})[：:]\s*(.*)$")
TITLE = re.compile(r"^# ADR-(\d{4})\s+(.+?)\s*$")
ADR_REF = re.compile(r"ADR-(\d{4})")
DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
EVOLUTION_HEADING = re.compile(r"^##\s+(?:\d+\.\s*)?演进\s*$")
TAG_SPLIT = re.compile(r"[、,，]")


@dataclass
class Adr:
    path: Path
    number: str = ""
    title: str = ""
    fields: Dict[str, str] = field(default_factory=dict)
    status: str = ""
    date: str = ""
    tags: List[str] = field(default_factory=list)
    supersedes: List[str] = field(default_factory=list)
    superseded_by: List[str] = field(default_factory=list)
    evolution: List[Tuple[str, str]] = field(default_factory=list)   # (date, what changed)

    @property
    def name(self) -> str:
        return f"ADR-{self.number}"

    @property
    def link(self) -> str:
        return f"[{self.name}]({self.path.name})"

    @property
    def state(self) -> str:
        """What the index shows: an adopted ADR that later ones replaced in part says so."""
        if self.status == "已采纳" and self.superseded_by:
            return "已采纳，部分被取代"
        return self.status

    @property
    def retro(self) -> bool:
        return "补记" in self.fields


def parse_date(text: str) -> Optional[str]:
    m = DATE.match(text.strip())
    if not m:
        return None
    try:
        dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return m.group(0)


def cells(row: str) -> List[str]:
    """Cells of one Markdown table row; a pipe inside a code span or after a backslash is text."""
    out: List[str] = []
    buf: List[str] = []
    in_code = False
    i = 0
    body = row.strip()
    if body.startswith("|"):
        body = body[1:]
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body) and body[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            out.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    if "".join(buf).strip():
        out.append("".join(buf).strip())
    return out


def parse_adr(path: Path) -> Tuple[Adr, List[str]]:
    adr = Adr(path=path)
    problems: List[str] = []
    rel = path.relative_to(REPO_ROOT).as_posix()
    lines = path.read_text(encoding="utf-8").splitlines()

    head_at = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    m = TITLE.match(lines[head_at]) if head_at is not None else None
    if not m:
        problems.append(f"{rel}: 第一个标题要写成「# ADR-NNNN 标题」")
        return adr, problems
    adr.number, adr.title = m.group(1), m.group(2)
    if not path.name.startswith(adr.number + "-"):
        problems.append(f"{rel}: 文件名的编号与标题里的 {adr.name} 不一致")

    body_at = len(lines)
    for i in range(head_at + 1, len(lines)):
        if lines[i].startswith("## "):
            body_at = i
            break
        fm = FIELD.match(lines[i])
        if fm:
            key = fm.group(1)
            if key in adr.fields:
                problems.append(f"{rel}: 头部的「{key}」写了两次")
            adr.fields[key] = fm.group(2).strip()

    for key in REQUIRED:
        if not adr.fields.get(key):
            problems.append(f"{rel}: 头部缺「{key}」")

    status_text = adr.fields.get("状态", "")
    adr.status = re.split(r"[（(]", status_text, maxsplit=1)[0].strip()
    if status_text and adr.status not in STATUSES:
        problems.append(f"{rel}: 状态「{adr.status}」不在 {'、'.join(STATUSES)} 之内")

    date_text = adr.fields.get("日期", "")
    adr.date = parse_date(date_text) or ""
    if date_text and not adr.date:
        problems.append(f"{rel}: 日期要以 YYYY-MM-DD 开头，现为「{date_text}」")

    dimension = adr.fields.get("维度", "")
    if dimension and dimension not in DIMENSIONS:
        problems.append(f"{rel}: 维度「{dimension}」不在登记的维度之内（见 scripts/adr-index.py 的 DIMENSIONS）")

    adr.tags = [t.strip() for t in TAG_SPLIT.split(adr.fields.get("标签", "")) if t.strip()]
    if len(set(adr.tags)) != len(adr.tags):
        problems.append(f"{rel}: 标签有重复")
    if any("|" in t or "`" in t for t in adr.tags):
        problems.append(f"{rel}: 标签里不要写竖线或反引号")

    summary = adr.fields.get("摘要", "")
    if "|" in summary:
        problems.append(f"{rel}: 摘要里不要写竖线（索引把它放进表格）")

    adr.supersedes = sorted(set(ADR_REF.findall(adr.fields.get("取代", ""))))
    adr.superseded_by = sorted(set(ADR_REF.findall(adr.fields.get("被取代", ""))))
    if adr.number in adr.supersedes or adr.number in adr.superseded_by:
        problems.append(f"{rel}: 「取代」「被取代」里出现了它自己")
    if adr.status == "已被取代" and not adr.superseded_by:
        problems.append(f"{rel}: 状态是「已被取代」，「被取代」里要写取代它的 ADR 编号")

    start = next((i for i in range(body_at, len(lines)) if EVOLUTION_HEADING.match(lines[i])), None)
    if start is not None:
        previous = ""
        for line in lines[start + 1:]:
            if line.startswith("## "):
                break
            if not line.lstrip().startswith("|"):
                continue
            row = cells(line)
            when = parse_date(row[0]) if row else None
            if not when:
                continue        # the header row and the separator row
            if len(row) < 2 or not row[1]:
                problems.append(f"{rel}: 「演进」表 {when} 一行缺第二格（变化）")
                continue
            if previous and when < previous:
                problems.append(f"{rel}: 「演进」表要按日期从早到晚排，{when} 排在了 {previous} 后面")
            previous = when
            adr.evolution.append((when, row[1]))
    return adr, problems


def load() -> Tuple[List[Adr], List[str]]:
    adrs: List[Adr] = []
    problems: List[str] = []
    for path in sorted(ADR_DIR.glob("[0-9][0-9][0-9][0-9]-*.md")):
        adr, found = parse_adr(path)
        problems.extend(found)
        if adr.number:
            adrs.append(adr)

    by_number: Dict[str, Adr] = {}
    for adr in adrs:
        if adr.number in by_number:
            problems.append(f"{adr.name} 有两份文件：{by_number[adr.number].path.name} 与 {adr.path.name}")
        by_number[adr.number] = adr

    for adr in adrs:
        for other in adr.supersedes:
            if other not in by_number:
                problems.append(f"{adr.name} 的「取代」提到不存在的 ADR-{other}")
            elif adr.number not in by_number[other].superseded_by:
                problems.append(f"{adr.name} 写了取代 ADR-{other}，ADR-{other} 的「被取代」里却没有 {adr.name}")
        for other in adr.superseded_by:
            if other not in by_number:
                problems.append(f"{adr.name} 的「被取代」提到不存在的 ADR-{other}")
            elif adr.number not in by_number[other].supersedes:
                problems.append(f"{adr.name} 写了被 ADR-{other} 取代，ADR-{other} 的「取代」里却没有 {adr.name}")
    return adrs, problems


def escape(text: str) -> str:
    return text.replace("|", "\\|")


def refs(numbers: List[str], by_number: Dict[str, Adr]) -> str:
    return "、".join(by_number[n].link for n in numbers if n in by_number) or "—"


def render(adrs: List[Adr]) -> str:
    by_number = {a.number: a for a in adrs}
    out: List[str] = []
    retro = sum(1 for a in adrs if a.retro)
    out.append(f"共 {len(adrs)} 篇，其中 {retro} 篇是事后补记（头部带「补记」一行）。")
    out.append("")

    out.append("## 按编号")
    out.append("")
    out.append("| 编号 | 标题 | 状态 | 决定日期 | 维度 | 一句话 |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for a in adrs:
        out.append(f"| {a.link} | {escape(a.title)} | {a.state} | {a.date} | {a.fields.get('维度', '')} | {escape(a.fields.get('摘要', ''))} |")
    out.append("")

    out.append("## 按维度")
    out.append("")
    for name, what in DIMENSIONS.items():
        out.append(f"### {name}")
        out.append("")
        out.append(f"{what}。")
        out.append("")
        members = sorted((a for a in adrs if a.fields.get("维度") == name), key=lambda a: (a.date, a.number))
        if not members:
            out.append("还没有 ADR。")
        for a in members:
            out.append(f"- {a.date} {a.link} {a.title}（{a.state}）：{a.fields.get('摘要', '')}")
        out.append("")

    out.append("## 按时间线")
    out.append("")
    out.append("每篇 ADR 的决定日期，加上各篇「演进」表里记的后续变化，从早到晚排。")
    out.append("")
    out.append("| 日期 | ADR | 发生了什么 | 维度 |")
    out.append("| --- | --- | --- | --- |")
    events: List[Tuple[str, str, int, str, Adr]] = []
    for a in adrs:
        what = f"定下：{a.title}"
        if a.supersedes:
            what += "（取代或修订 " + "、".join(f"ADR-{n}" for n in a.supersedes) + " 的一部分或全部）"
        dated = {when for when, _ in a.evolution}
        if a.date not in dated:
            events.append((a.date, a.number, 0, what, a))
        for order, (when, change) in enumerate(a.evolution, start=1):
            events.append((when, a.number, order, change, a))
    for when, _, _, what, a in sorted(events, key=lambda e: (e[0], e[1], e[2])):
        out.append(f"| {when} | {a.link} | {escape(what)} | {a.fields.get('维度', '')} |")
    out.append("")

    out.append("## 按状态")
    out.append("")
    groups = (
        ("已采纳", "现行，全文有效"),
        ("已采纳，部分被取代", "现行，但其中一部分已被后来的 ADR 取代或修订，读时对照「被取代」一行"),
        ("已被取代", "整篇被后来的 ADR 取代，只作历史"),
        ("已作废", "不再执行，也没有替代"),
        ("提议中", "还没有确认"),
    )
    for state, meaning in groups:
        members = [a for a in adrs if a.state == state]
        out.append(f"### {state}（{len(members)}）")
        out.append("")
        out.append(f"{meaning}。")
        out.append("")
        for a in members:
            tail = f"；被 {refs(a.superseded_by, by_number)} 取代或修订" if a.superseded_by else ""
            out.append(f"- {a.link} {a.title}{tail}")
        if not members:
            out.append("没有。")
        out.append("")

    out.append("## 取代关系")
    out.append("")
    linked = [a for a in adrs if a.supersedes or a.superseded_by]
    if linked:
        out.append("箭头从后来的 ADR 指向它取代或修订的那一篇；取代的是哪一节，见两篇各自头部的「取代」「被取代」。")
        out.append("")
        out.append("```mermaid")
        out.append("flowchart LR")
        for a in linked:
            label = a.title.replace('"', "'")
            out.append(f'  A{a.number}["{a.name}<br/>{label}"]')
        for a in adrs:
            for n in a.supersedes:
                if n in by_number:
                    out.append(f"  A{a.number} --> A{n}")
        out.append("```")
        out.append("")
        out.append("| ADR | 它取代或修订了 | 取代或修订它的 |")
        out.append("| --- | --- | --- |")
        for a in linked:
            out.append(f"| {a.link} {escape(a.title)} | {refs(a.supersedes, by_number)} | {refs(a.superseded_by, by_number)} |")
    else:
        out.append("还没有互相取代的 ADR。")
    out.append("")

    out.append("## 按标签")
    out.append("")
    tags: Dict[str, List[Adr]] = {}
    for a in adrs:
        for tag in a.tags:
            tags.setdefault(tag, []).append(a)
    out.append("| 标签 | ADR |")
    out.append("| --- | --- |")
    for tag in sorted(tags, key=lambda t: (t.lower(), t)):
        out.append(f"| {escape(tag)} | {'、'.join(a.link for a in tags[tag])} |")
    out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def splice(current: str, generated: str) -> Optional[str]:
    """Put `generated` between the markers; None when the markers are missing or out of order."""
    start = current.find(START_MARK)
    end = current.find(END_MARK)
    if start < 0 or end < 0 or end < start:
        return None
    return current[: start + len(START_MARK)] + "\n\n" + generated + "\n" + current[end:]


def as_json(adrs: List[Adr]) -> str:
    return json.dumps(
        [
            {
                "id": a.name,
                "title": a.title,
                "file": a.path.relative_to(REPO_ROOT).as_posix(),
                "status": a.state,
                "date": a.date,
                "dimension": a.fields.get("维度", ""),
                "tags": a.tags,
                "summary": a.fields.get("摘要", ""),
                "supersedes": [f"ADR-{n}" for n in a.supersedes],
                "superseded_by": [f"ADR-{n}" for n in a.superseded_by],
                "retroactive": a.retro,
                "evolution": [{"date": when, "change": change} for when, change in a.evolution],
            }
            for a in adrs
        ],
        ensure_ascii=False,
        indent=2,
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Change nothing; fail on a bad header or a stale index.")
    mode.add_argument("--json", action="store_true", help="Print the parsed records as JSON.")
    args = parser.parse_args(argv)

    adrs, problems = load()
    if args.json:
        print(as_json(adrs))
        for problem in problems:
            print(f"ERROR {problem}", file=sys.stderr)
        return 1 if problems else 0

    index = ADR_DIR / INDEX_NAME
    rel = index.relative_to(REPO_ROOT).as_posix()
    current = index.read_text(encoding="utf-8") if index.is_file() else None
    wanted = splice(current, render(adrs)) if current is not None else None
    if current is None:
        problems.append(f"{rel} 不存在")
    elif wanted is None:
        problems.append(f"{rel} 里找不到成对的 adr-index:start / adr-index:end 标记")

    if problems:
        for problem in problems:
            print(f"ERROR {problem}", file=sys.stderr)
        return 1
    assert current is not None and wanted is not None
    if args.check:
        if current != wanted:
            print(f"ERROR {rel} 的索引与各篇 ADR 的头部不一致，运行 python3 scripts/adr-index.py 重新生成", file=sys.stderr)
            return 1
        print(f"OK {len(adrs)} 篇 ADR，索引与头部一致")
        return 0
    if current != wanted:
        index.write_text(wanted, encoding="utf-8")
        print(f"已更新 {rel}（{len(adrs)} 篇 ADR）")
    else:
        print(f"{rel} 无变化（{len(adrs)} 篇 ADR）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
