#!/usr/bin/env python3
"""Acceptance tests for the task「把各规划文件末尾的『附：历次变更说明』并进正文」(规划/00 §8，负责人 2026-12-25).

When they run. A file is "in play" once its appendix differs from the one on main where this branch started.
With no file in play the tests are skipped, so they cost other pull requests nothing. With
CHECK_GOAL=appendix-merge in the environment (set in the cloud environment for this task) every file that has
an appendix on main is in play, and an untouched appendix is a failure.

What done means for a file in play:
  1. the appendix is gone, and no other change-note section took its place;
  2. its limits in scripts/doc-limits.json are down to zero for the appendix and no higher for the top;
  3. every dated paragraph the appendix had is in the ledger docs/changes/<日期>-附录并入正文.csv with what
     became of it, and the ledger's claims can be checked against the files;
  4. in 规划/08, no number that a rule or its 细则 stated on main is missing from that rule now;
  5. nothing outside 规划/, scripts/doc-limits.json and the two ledger files was touched.

What these tests cannot judge: whether a paragraph marked 只记经过 really was history only, and whether text
merged into the body says the same thing as before. That is for the reviewer, from the ledger and the diff."""
import collections
import csv
import importlib.util
import json
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import planning_baseline as pb  # noqa: E402

spec = importlib.util.spec_from_file_location("check_doc_size", pb.ROOT / "scripts" / "check-doc-size.py")
size = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = size
spec.loader.exec_module(size)

FORCED = os.environ.get("CHECK_GOAL") == "appendix-merge"
LEDGER_GLOB = "*-附录并入正文.csv"
COLUMNS = ["文件", "序号", "日期", "处置", "去向", "说明"]
IN_BODY = {"正文已有", "并入正文"}          # 去向 names where; it must be found in the file
HISTORY, OWNER = "只记经过", "待负责人定"   # dropped as history / kept word for word in the record for the owner
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
RULE_ROW = re.compile(r"^\|\s*[~*]*(BR-[A-Z]+-\d+[a-z]?)[~*]*\s*\|")
RULE_DETAIL = re.compile(r"^#### (BR-[A-Z]+-\d+[a-z]?) 细则")
ANY_HEADING = re.compile(r"^#{1,4}\s")


def appendix_lines(text: str) -> list[str]:
    """The lines under the appendix heading, up to the next heading of its level or above."""
    out, level = [], 0
    for line in text.split("\n"):
        match = size.HEADING.match(line)
        if match and match.group(2).startswith(size.NOTES_TITLE):
            level = len(match.group(1))
        elif match and level and len(match.group(1)) <= level:
            level = 0
        elif level:
            out.append(line)
    return out


def dated(text: str) -> list[str]:
    return [line for line in appendix_lines(text) if size.DATED.match(line)]


def rule_numbers(text: str) -> dict[str, collections.Counter]:
    """For each rule of a 规划/08 file, the numbers in its table row and its 细则, appendix left out."""
    found, current, level = collections.defaultdict(collections.Counter), None, 0
    for line in text.split("\n"):
        heading = size.HEADING.match(line)
        if heading and heading.group(2).startswith(size.NOTES_TITLE):
            level, current = len(heading.group(1)), None
            continue
        if heading and level and len(heading.group(1)) <= level:
            level = 0
        if level:
            continue
        row, detail = RULE_ROW.match(line), RULE_DETAIL.match(line)
        if detail:
            current = detail.group(1)
        elif ANY_HEADING.match(line):
            current = None
        rule = row.group(1) if row else current
        if rule:
            found[rule].update(NUMBER.findall(line))
    return found


class AppendixMerge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commit = pb.base()
        if cls.commit is None:
            raise unittest.SkipTest("没有 origin/main 可比")
        cls.before, cls.after = pb.base_files(cls.commit), pb.now_files()
        had = {name for name, text in cls.before.items() if appendix_lines(text)}
        cls.in_play = sorted(name for name in had
                             if FORCED or appendix_lines(cls.after.get(name, "")) != appendix_lines(cls.before[name]))
        if not cls.in_play:
            raise unittest.SkipTest("这条分支没有动任何附录，也没有设 CHECK_GOAL=appendix-merge")
        ledgers = sorted((pb.ROOT / "docs" / "changes").glob(LEDGER_GLOB))
        cls.ledger_path = ledgers[0] if len(ledgers) == 1 else None
        cls.rows = []
        if cls.ledger_path:
            with cls.ledger_path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                cls.columns, cls.rows = reader.fieldnames, list(reader)

    def test_1_appendix_is_gone(self):
        for name in self.in_play:
            with self.subTest(name):
                self.assertIn(name, self.after, "文件不见了：这个任务不删、不改名规划文件")
                notes = size.notes_of(self.after[name])
                self.assertEqual((notes.chars, notes.dated, notes.elsewhere), (0, 0, ()),
                                 "附录还在，或者变更说明换了个标题留在文件里")

    def test_2_limits_only_go_down(self):
        now = json.loads((pb.ROOT / "scripts" / "doc-limits.json").read_text(encoding="utf-8"))
        was = json.loads(pb.git("show", f"{self.commit}:scripts/doc-limits.json"))
        for name in self.in_play:
            with self.subTest(name):
                new, old = {**now["default"], **now["files"].get(name, {})}, {**was["default"], **was["files"].get(name, {})}
                self.assertEqual((new["notes_chars"], new["notes_dated"]), (0, 0),
                                 "附录的上限还没有收到 0：运行 python3 scripts/check-doc-size.py --tighten")
                self.assertLessEqual(new["head_chars"], old["head_chars"], "开头的字数上限被调高了")
                self.assertLessEqual(new["head_dated"], old["head_dated"], "开头的日期段数上限被调高了")

    def test_3_every_paragraph_is_accounted_for(self):
        self.assertIsNotNone(self.ledger_path, f"docs/changes/ 下要有且只有一份 {LEDGER_GLOB}")
        self.assertEqual(self.columns, COLUMNS, "去向清单的表头不对")
        record = self.ledger_path.with_suffix(".md")
        self.assertTrue(record.is_file(), f"缺变更记录 {record.name}（00 §8）")
        record_text = record.read_text(encoding="utf-8")
        by_key = collections.defaultdict(list)
        for row in self.rows:
            by_key[(row["文件"], row["序号"])].append(row)
        for name in self.in_play:
            paragraphs = dated(self.before[name])
            self.assertEqual({key[1] for key in by_key if key[0] == name}, {str(n) for n in range(1, len(paragraphs) + 1)},
                             f"{name}：附录原有 {len(paragraphs)} 段带日期的说明，清单里的序号要从 1 到 {len(paragraphs)} 一段不落、不多")
            for number, paragraph in enumerate(paragraphs, 1):
                with self.subTest(f"{name} 第 {number} 段"):
                    rows = by_key[(name, str(number))]
                    self.assertEqual(len(rows), 1, "同一段登记了不止一行")
                    row = rows[0]
                    self.assertEqual(row["日期"], DATE.search(paragraph).group(0), "日期和附录里这一段对不上，序号可能错位了")
                    self.assertIn(row["处置"], IN_BODY | {HISTORY, OWNER})
                    if row["处置"] in IN_BODY:
                        self.assertTrue(row["去向"].strip(), "要写去向：正文里的标题或条目编号，原样照抄")
                        self.assertIn(row["去向"].strip(), self.after[name], "去向在这个文件现在的正文里找不到")
                    elif row["处置"] == HISTORY:
                        self.assertTrue(row["说明"].strip(), "只记经过的要写一句为什么正文不需要它")
                    else:
                        self.assertIn(paragraph.strip(), record_text, "待负责人定的段落要原样抄进变更记录，一个字不改")

    def test_4_rule_numbers_survive(self):
        for name in self.in_play:
            if "/08_业务规则/" not in name:
                continue
            now = rule_numbers(self.after.get(name, ""))
            for rule, numbers in rule_numbers(self.before[name]).items():
                with self.subTest(f"{name} {rule}"):
                    missing = numbers - now.get(rule, collections.Counter())
                    self.assertFalse(missing, f"这条规则的表格行和细则里，主干上有的数字现在少了：{dict(missing)}")

    def test_5_nothing_else_was_touched(self):
        allowed = re.compile(r"^(规划/.*\.md|scripts/doc-limits\.json|docs/changes/[^/]*-附录并入正文\.(csv|md))$")
        stray = [path for path in pb.changed_paths(self.commit) if not allowed.match(path)]
        self.assertFalse(stray, f"这个任务只改规划文件、字数上限登记和两份去向文件，这些不在范围内：{stray}")


if __name__ == "__main__":
    unittest.main()
