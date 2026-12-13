#!/usr/bin/env python3
"""Planning source contracts and acceptance evidence, with no engineering checkout required."""

import csv
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import kanban as kb


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.board = kb.Board(Path(tmp) / "no-code", Path(tmp) / "no-runs", True).get()
        cls.cards = {row["id"]: row for row in cls.board["open_items"]}
        cls.dimensions = {d["key"]: d for d in cls.board["planning"]["dimensions"]}

    def test_direct_design_dispatch_stays_separate_from_the_fix_program(self):
        tasks = {row["id"]: row for row in self.board["tasks"]}
        self.assertIn("DS-02", tasks)
        self.assertEqual(tasks["DS-02"]["state"], "in_progress")
        self.assertEqual(tasks["DS-02"]["deps"], ["APP-01", "APP-02", "APP-03", "HM-01", "HM-02", "HM-03"])
        self.assertNotIn("F1-07e", tasks)
        self.assertIn("F1-07", tasks)
        self.assertFalse(self.board["warnings"])

    def test_only_ready_decisions_reach_the_owner_queue(self):
        self.assertEqual(self.cards["新人-01"]["kind"], "decision")
        self.assertEqual(self.cards["新人-01"]["status"], "open")
        for n in range(1, 7):
            row = self.cards[f"字段-{n:02d}"]
            self.assertEqual((row["kind"], row["status"]), ("validation", "blocked"))
            self.assertIn("V-", row["due"])

    def test_void_gap_is_preserved_but_not_counted_as_outstanding(self):
        self.assertEqual(self.cards["规则缺口 G-20"]["status"], "void")
        self.assertEqual(self.dimensions["gaps"]["buckets"].get("void"), 1)
        self.assertNotIn("待确认", self.cards["规则缺口 G-20"]["status_raw"])

    def test_cap_dash_is_not_a_release_requirement(self):
        note = self.dimensions["gaps"]["note"]
        self.assertNotIn("必过项", note)
        self.assertIn("CAP", note)
        self.assertIn("启用", note)

    def test_confirmed_defaults_are_counted_by_status(self):
        cards = [c for c in self.cards.values() if c["group"].startswith("00 §3.2")]
        self.assertEqual([c["status"] for c in cards], ["done", "done"])
        self.assertEqual(self.dimensions["decisions"]["buckets"], {"done": 46})
        self.assertEqual(self.dimensions["decisions"]["pct"], 100)

    def test_missing_empty_and_malformed_default_tables_are_distinguished(self):
        header = "| # | 事项 | 默认 | 为什么 | 截止 |\n| --- | --- | --- | --- | --- |"
        for name, contents in (("缺少", ""), ("表头", header.replace("截止", "期限")), ("空表", header)):
            with self.subTest(name=name):
                notes = []
                text = "# 总览\n### 3.2 默认决策\n" + contents
                with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_OVERVIEW, text)):
                    kb.parse_decisions(kb.Items([], kb.date.today()), notes.append)
                self.assertTrue(any("§3.2" in note and name in note for note in notes), notes)

    def test_responsibility_hint_is_based_on_actual_owners(self):
        hint = self.board["planning"]["headline"][1]["hint"]
        for owner in ("法务", "代理可自定", "实测", "待确认"):
            self.assertIn(owner, hint)

    def test_evidence_and_waiver_are_required_even_when_result_looks_successful(self):
        records = io.StringIO()
        out = csv.writer(records)
        out.writerow(["结果", "验收人", "验收日期", "证据路径", "豁免人", "备注（缺陷单）"])
        out.writerow(["pass", "ci:15", "2026-10-01", "evidence/a", "—", "—"])
        out.writerow(["waived", "负责人", "2026-10-01", "evidence/b", "负责人", "缺陷 #123"])
        out.writerow(["pass", "—", "—", "—", "—", "—"])
        out.writerow(["waived", "负责人", "2026-10-01", "evidence/c", "—", "—"])
        out.writerow(["waived", "负责人", "2026-10-01", "evidence/d", "负责人", "以后处理"])
        out.writerow(["fail", "负责人", "2026-10-01", "evidence/e", "—", "—"])
        with mock.patch.object(kb, "git_text", side_effect=[None, records.getvalue(), None]):
            stats = kb.code_metrics(kb.Repo("."), "HEAD", "HEAD")["acceptance"]
        self.assertEqual((stats["rows"], stats["passed"], stats["incomplete"]), (6, 2, 3))

    def test_waiver_needs_a_defect_reference_not_a_planning_identifier(self):
        header = "结果,验收人,验收日期,证据路径,豁免人,备注（条件项未启用原因 / 缺陷单）\n"
        for valid, notes in (
                (False, ("CAP-JD-11 鸿蒙端未验证，条件项未启用", "按 BR-ID-16 改版",
                         "AC-S1-01", "V-48", "PR #123", "DSX-85", "缺陷单号待补")),
                (True, ("缺陷 #123", "#456", "BUG-123", "https://example.org/p/issues/5",
                        "缺陷单号：128", "缺陷单 DEFECT-102"))):
            for note in notes:
                with self.subTest(note=note):
                    counts = kb.acceptance_records(header + f"waived,负责人,2026-10-20,evidence/x,负责人,{note}")
                    self.assertEqual((counts["passed"], counts["incomplete"]), (int(valid), int(not valid)))

    def test_placeholders_and_impossible_dates_are_not_evidence(self):
        header = "结果,验收人,验收日期,证据路径,豁免人,备注\n"
        for i in (1, 2, 3, 4):
            for value in ("——", "－", "— —", "TBD", "待补") + (("2026-02-29", "随时") if i == 2 else ()):
                with self.subTest(column=i, value=value):
                    row = ["waived", "负责人", "2026-10-20", "evidence/x", "负责人", "缺陷 #123"]
                    row[i] = value
                    self.assertEqual(kb.acceptance_records(header + ",".join(row))["incomplete"], 1)


if __name__ == "__main__":
    unittest.main()
