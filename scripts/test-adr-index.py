#!/usr/bin/env python3
"""Tests for scripts/adr-index.py: header parsing, the checks, and the generated index."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Iterator, List
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "adr-index.py"

spec = importlib.util.spec_from_file_location("adr_index", SCRIPT_PATH)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
sys.modules["adr_index"] = mod
spec.loader.exec_module(mod)


def adr(number: str, title: str, **fields: str) -> str:
    head: Dict[str, str] = {
        "状态": "已采纳（负责人 2026-01-01 确认）",
        "日期": "2026-01-01",
        "维度": "技术栈与数据",
        "标签": "甲、乙",
        "摘要": "一句话。",
        "取代": "无",
        "被取代": "无",
    }
    head.update(fields)
    body = fields.get("_body", "## 1. 背景\n\n正文。\n")
    lines = [f"- {key}：{value}" for key, value in head.items() if not key.startswith("_")]
    return f"# ADR-{number} {title}\n\n" + "\n".join(lines) + "\n\n" + body


INDEX = f"# 索引\n\n手写的开头。\n\n{mod.START_MARK}\n\n旧内容\n\n{mod.END_MARK}\n\n手写的结尾。\n"


@contextlib.contextmanager
def repo(files: Dict[str, str], index: str = INDEX) -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / "docs" / "adr"
        folder.mkdir(parents=True)
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        if index:
            (folder / "README.md").write_text(index, encoding="utf-8")
        with mock.patch.object(mod, "REPO_ROOT", root), mock.patch.object(mod, "ADR_DIR", folder):
            yield folder


def run(args: List[str]) -> "tuple[int, str, str]":
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = mod.main(args)
    return code, out.getvalue(), err.getvalue()


class AdrIndexTests(unittest.TestCase):
    def test_header_fields_are_read(self) -> None:
        with repo({"0001-甲.md": adr("0001", "甲", 标签="PostgreSQL、pg-boss, D17", 补记="2026-12-25 整理")}):
            adrs, problems = mod.load()
        self.assertEqual(problems, [])
        self.assertEqual((adrs[0].number, adrs[0].title, adrs[0].status, adrs[0].date), ("0001", "甲", "已采纳", "2026-01-01"))
        self.assertEqual(adrs[0].tags, ["PostgreSQL", "pg-boss", "D17"])
        self.assertTrue(adrs[0].retro)

    def test_a_missing_or_unknown_field_is_reported(self) -> None:
        cases = {
            "头部缺「摘要」": adr("0001", "甲", 摘要=""),
            "不在登记的维度之内": adr("0001", "甲", 维度="别的"),
            "状态「草稿」不在": adr("0001", "甲", 状态="草稿"),
            "日期要以 YYYY-MM-DD 开头": adr("0001", "甲", 日期="十月一日"),
            "标签有重复": adr("0001", "甲", 标签="甲、甲"),
            "文件名的编号与标题里的": adr("0002", "甲"),
            "「被取代」里要写取代它的 ADR 编号": adr("0001", "甲", 状态="已被取代"),
        }
        for needle, text in cases.items():
            with repo({"0001-甲.md": text}):
                _, problems = mod.load()
            self.assertTrue(any(needle in p for p in problems), f"{needle!r} not in {problems}")

    def test_a_date_that_is_no_date_is_refused(self) -> None:
        with repo({"0001-甲.md": adr("0001", "甲", 日期="2026-02-30")}):
            _, problems = mod.load()
        self.assertTrue(any("日期要以" in p for p in problems))

    def test_supersede_links_must_be_written_on_both_sides(self) -> None:
        one_sided = {
            "0001-甲.md": adr("0001", "甲"),
            "0002-乙.md": adr("0002", "乙", 取代="ADR-0001 §2"),
        }
        with repo(one_sided):
            _, problems = mod.load()
        self.assertEqual(len(problems), 1)
        self.assertIn("ADR-0001 的「被取代」里却没有 ADR-0002", problems[0])

        paired = dict(one_sided)
        paired["0001-甲.md"] = adr("0001", "甲", 被取代="§2 由 ADR-0002 取代；其余不变")
        with repo(paired):
            adrs, problems = mod.load()
        self.assertEqual(problems, [])
        self.assertEqual(adrs[0].state, "已采纳，部分被取代")
        self.assertEqual(adrs[1].state, "已采纳")

        with repo({"0001-甲.md": adr("0001", "甲", 取代="ADR-0009")}):
            _, problems = mod.load()
        self.assertTrue(any("不存在的 ADR-0009" in p for p in problems))

    def test_a_reference_outside_the_two_lines_is_no_supersede_link(self) -> None:
        with repo({"0001-甲.md": adr("0001", "甲"), "0002-乙.md": adr("0002", "乙", 相关="ADR-0001 §2")}):
            adrs, problems = mod.load()
        self.assertEqual(problems, [])
        self.assertEqual(adrs[1].supersedes, [])

    def test_evolution_rows_are_read_in_order(self) -> None:
        body = ("## 1. 背景\n\n正文。\n\n## 4. 演进\n\n| 日期 | 变化 | 出处 |\n| --- | --- | --- |\n"
                "| 2026-01-01 | 定下 | 甲 |\n| 2026-03-01 | 改成 `a|b` 两种 | 乙 |\n\n## 5. 出处\n\n| 2026-09-09 | 不算 | 丙 |\n")
        with repo({"0001-甲.md": adr("0001", "甲", _body=body)}):
            adrs, problems = mod.load()
        self.assertEqual(problems, [])
        self.assertEqual(adrs[0].evolution, [("2026-01-01", "定下"), ("2026-03-01", "改成 `a|b` 两种")])

        backwards = body.replace("2026-03-01", "2025-12-01")
        with repo({"0001-甲.md": adr("0001", "甲", _body=backwards)}):
            _, problems = mod.load()
        self.assertTrue(any("从早到晚" in p for p in problems))

    def test_the_index_keeps_hand_written_text_and_lists_every_view(self) -> None:
        body = "## 4. 演进\n\n| 日期 | 变化 | 出处 |\n| --- | --- | --- |\n| 2026-02-02 | 后来又改 | 乙 |\n"
        files = {
            "0001-甲.md": adr("0001", "甲", 被取代="§2 由 ADR-0002 取代", _body=body),
            "0002-乙.md": adr("0002", "乙", 日期="2026-01-15", 维度="部署与运维", 取代="ADR-0001 §2", 标签="乙、丙"),
        }
        with repo(files) as folder:
            code, out, err = run([])
            self.assertEqual((code, err), (0, ""))
            text = (folder / "README.md").read_text(encoding="utf-8")
            self.assertEqual(run(["--check"])[0], 0)
            # A header edited after the index was built makes the check fail until it is rebuilt.
            (folder / "0002-乙.md").write_text(files["0002-乙.md"].replace("一句话。", "另一句话。"), encoding="utf-8")
            code, _, err = run(["--check"])
            self.assertEqual(code, 1)
            self.assertIn("重新生成", err)
        self.assertTrue(text.startswith("# 索引\n\n手写的开头。\n"))
        self.assertTrue(text.endswith("手写的结尾。\n"))
        self.assertNotIn("旧内容", text)
        for heading in ("## 按编号", "## 按维度", "## 按时间线", "## 按状态", "## 取代关系", "## 按标签"):
            self.assertIn(heading, text)
        self.assertIn("| [ADR-0001](0001-甲.md) | 甲 | 已采纳，部分被取代 | 2026-01-01 | 技术栈与数据 | 一句话。 |", text)
        timeline = text[text.index("## 按时间线"):text.index("## 按状态")]
        rows = [line for line in timeline.splitlines() if line.startswith("| 2026")]
        self.assertEqual([row.split(" | ")[0] for row in rows], ["| 2026-01-01", "| 2026-01-15", "| 2026-02-02"])
        self.assertIn("取代或修订 ADR-0001", rows[1])
        self.assertIn("后来又改", rows[2])
        self.assertIn("A0002 --> A0001", text)
        self.assertIn("| 丙 | [ADR-0002](0002-乙.md) |", text)

    def test_an_index_without_markers_is_an_error_and_is_left_alone(self) -> None:
        with repo({"0001-甲.md": adr("0001", "甲")}, index="# 索引\n\n没有标记。\n") as folder:
            code, _, err = run([])
            self.assertEqual(code, 1)
            self.assertIn("标记", err)
            self.assertEqual((folder / "README.md").read_text(encoding="utf-8"), "# 索引\n\n没有标记。\n")

    def test_a_bad_header_writes_nothing(self) -> None:
        with repo({"0001-甲.md": adr("0001", "甲", 维度="别的")}) as folder:
            code, _, _ = run([])
            self.assertEqual(code, 1)
            self.assertEqual((folder / "README.md").read_text(encoding="utf-8"), INDEX)

    def test_the_repository_index_is_current(self) -> None:
        code, out, err = run(["--check"])
        self.assertEqual(code, 0, err)
        self.assertIn("索引与头部一致", out)


if __name__ == "__main__":
    unittest.main()
