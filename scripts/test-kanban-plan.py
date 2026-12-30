#!/usr/bin/env python3
"""Planning source contracts and acceptance evidence, with no engineering checkout required."""

import contextlib
import csv
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from git_test_support import git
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

    def test_what_the_triage_script_needs_leaves_the_board_with_the_card(self):
        """jev-triage.py is tested with cards written by hand; these are the ones the board really sends (F24, F65)."""
        rows = {"甲-01": "待确认；由负责人决定，不交给 Jev", "甲-02": "随便写的一句", "甲-03": "待确认"}
        text = "# 待补\n## A. 待确认\n| # | 问题 | 状态 | 截止 |\n| --- | --- | --- | --- |\n" + "\n".join(
            f"| {ident} | 问题 | {status} | 等法务意见后 |" for ident, status in rows.items())
        items = kb.Items([], kb.date.today())
        with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_PENDING, text)):
            kb.parse_pending(items, [].append)
        cards = {card["id"]: card for card in items.items}
        self.assertEqual(set(rows), set(cards))
        self.assertIn("不交给 Jev", cards["甲-01"].get("manual_reason", ""))
        self.assertEqual([False, True, False], [cards[ident]["status_unclassified"] for ident in rows])
        self.assertEqual({"等法务意见后"}, {card["due"] for card in cards.values()})

    def test_a_partly_settled_row_waits_for_whoever_is_left(self):
        text = "# 待补\n## A. 待确认\n| # | 问题 | 状态 |\n| --- | --- | --- |\n| 甲 | 问题 | 部分已确认，其余待法务确认 |\n| 乙 | 问题 | 待确认 |"
        items = kb.Items([], kb.date.today())
        with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_PENDING, text)):
            kb.parse_pending(items, [].append)
        self.assertEqual([("甲", "法务"), ("乙", "负责人")], [(card["id"], card["owner"]) for card in items.items])

    def test_every_line_of_work_is_read_in_running_text(self):
        for line in (name for name in kb.LINES if name != "DSX"):       # DSX keys have their own table and pattern
            with self.subTest(line=line):
                self.assertEqual([f"{line}-01", f"{line}-02"], kb.expand_task_ids(f"先做 {line}-01…02"))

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

    def test_a_row_without_its_leading_pipe_stays_in_the_table(self):
        text = "| 任务 | 内容 |\n| --- | --- |\n| B1-01 | 甲 |\nB1-02 | 乙 |\n| B1-03 | 丙 |\n"
        table, = kb.scan_tables(kb.DOC_TASKS, text)
        self.assertEqual([(line, cells[0]) for line, cells in table.rows], [(3, "B1-01"), (4, "B1-02"), (5, "B1-03")])
        # text of its own after a table is not a row, with or without a pipe in it
        for below in ("说明", "> 引用 | 竖线", "- 列表 | 竖线", "{.wide}", "    代码 | 竖线", "说明 \\| 转义"):
            with self.subTest(below=below):
                table, = kb.scan_tables(kb.DOC_TASKS, "| 任务 | 内容 |\n| --- | --- |\n| B1-01 | 甲 |\n" + below + "\n")
                self.assertEqual(len(table.rows), 1)

    def test_header_and_delimiter_rows_may_omit_the_leading_pipe(self):
        for head in ("任务 | 内容 |\n| --- | --- |", "| 任务 | 内容 |\n--- | --- |", "任务 | 内容\n--- | :-:"):
            with self.subTest(head=head):
                table, = kb.scan_tables(kb.DOC_TASKS, "说明 | 不是表\n\n" + head + "\n| B1-01 | 甲 |\nB1-02 | 乙\n")
                self.assertTrue(table.ruled)
                self.assertEqual((table.header, [cells[0] for _, cells in table.rows]), (["任务", "内容"], ["B1-01", "B1-02"]))

    def test_a_file_that_is_gone_leaves_no_warning_behind(self):
        gone = kb.CAPS / "99-没有这个文件.md"
        cached = {gone: (0, kb.scan_tables(gone, "| 1 | 2 |\n"))}
        for commit, files in ((None, {}), ("abc", {})):
            with mock.patch.dict(kb.TABLE_CACHE, cached, clear=True), mock.patch.object(kb, "DOCS", kb.Docs()):
                kb.DOCS.commit, kb.DOCS.files = commit, files
                self.assertEqual(list(kb.headless_rows()) + list(kb.short_rows()), [])

    def test_rows_cut_off_from_their_header_fail_the_check(self):
        ruled = "| 任务 | 内容 |\n| --- | --- |\n| B1-01 | 甲 |\n"
        for name, text, lines in (("完整", ruled, None), ("中间空行", ruled + "\n| B1-02 | 乙 |\n| B1-03 | 丙 |\n", "5"),
                                  ("没有分隔行", "| 任务 | 内容 |\n| B1-01 | 甲 |\n", "1")):
            with self.subTest(name=name), mock.patch.dict(kb.TABLE_CACHE, clear=True):
                kb.TABLE_CACHE[kb.DOC_TASKS] = (0, kb.scan_tables(kb.DOC_TASKS, text))
                found = list(kb.headless_rows())
                self.assertEqual(len(found), 0 if lines is None else 1)
                if lines:
                    self.assertIn(f"第 {lines} 行起", found[0])

    def test_dates_without_a_year_follow_the_start_of_the_plan(self):
        for text, day in (("09-29", "2026-09-29"), ("12-28", "2026-12-28"), ("01-15 提审前", "2027-01-15"),
                          ("2026-01-15", "2026-01-15")):
            self.assertEqual(kb.due_date(text, []).isoformat(), day)
        self.assertIsNone(kb.due_date("02-30", []))
        item = kb.Items([], kb.date(2026, 12, 16)).add("x", "decision", "g", "t", "待确认", kb.DOC_PENDING, 1, due="01-15")
        self.assertFalse(item["overdue"])
        text = "| 周 | 日期 |\n| --- | --- |\n| W13 | 12-28 → 01-03 |\n| W14 | 01-04 → 01-10 |\n"
        with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_TASKS, text)):
            weeks = kb.parse_weeks(self.fail)
        self.assertEqual([(w["start"], w["end"]) for w in weeks], [("2026-12-28", "2027-01-03"), ("2027-01-04", "2027-01-10")])
        text = "| 里程碑 | 时间 | 阶段 | 出门 |\n| --- | --- | --- | --- |\n| M6 | 01-20 | S4 | x |\n"
        with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_OVERVIEW, text)):
            stone, = kb.parse_milestones([], kb.date(2026, 12, 16), self.fail)
        self.assertEqual((stone["date"], stone["when_state"]), ("2027-01-20", "next"))


class CheckExitTests(unittest.TestCase):
    """--check passes or fails on this repository alone; what lies next to it is only reported."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.code, self.runs = self.root / "code", self.root / "runs"

    def ledger(self, files, ref="refs/remotes/origin/main"):
        self.code.mkdir()
        git(self.code, "init", "-q", "-b", "main")
        for name, text in files.items():
            path = self.code / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git(self.code, "add", ".")
        git(self.code, "commit", "--allow-empty", "-qm", "test: synthetic ledger")
        if ref:
            git(self.code, "update-ref", ref, "HEAD")

    def check(self):
        out = io.StringIO()
        env = {"COULI_CODE_REPO": str(self.code), "COULI_RUNS_DIR": str(self.runs)}
        with mock.patch.dict(os.environ, env), mock.patch.object(kb, "DOCS", kb.Docs()), \
                mock.patch("sys.argv", ["kanban.py", "--check", "--local", "--fetch", "0"]), contextlib.redirect_stdout(out):
            code = kb.main()
        return code, out.getvalue()

    def assert_only_noted(self, *phrases):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("WARN:", out)
        noted = [line for line in out.splitlines() if line.startswith("NOTE:")]
        for phrase in phrases:
            self.assertTrue(any(phrase in line for line in noted), (phrase, noted))

    def test_ledger_that_disagrees_with_the_plan_is_noted_not_failed(self):
        self.ledger({"ops/tasks/B1-99a.yaml": "id: B1-99a\nstatus: todo\ndeps: []\n",      # no such task in 05
                     "ops/tasks/B1-21a.yaml": "id: B1-21a\nstatus: todo\ndeps: []\n",      # its parent is void
                     "ops/tasks/B1-02a.yaml": "id: B1-02a\nstatus: todo\ndeps: 1\n"})
        self.assert_only_noted("对不上 05 的编号：B1-99a", "B1-21 已作废", "依赖格式不正确")
        board = kb.Board(self.code, self.runs, True).get()
        self.assertIn("B1-99a", str(board["warnings"]), "the page shows it where it always did")

    def test_missing_or_unreadable_neighbours_do_not_fail_the_check(self):
        self.assert_only_noted("没有读到工程台账")                       # neither directory exists
        self.code.mkdir()
        self.assert_only_noted("没有读到工程台账")                       # not a git repository
        (self.code / ".git").write_text("broken", encoding="utf-8")
        self.assert_only_noted("没有读到工程台账")
        self.code = self.root / ("x" * 300)                           # even looking at it raises OSError
        self.runs = self.root / ("y" * 300)
        self.assert_only_noted("没有读到工程台账")

    def test_unconfirmed_empty_or_damaged_ledger_does_not_fail_the_check(self):
        self.ledger({"ops/tasks/B1-02a.yaml": "}{\n\x00: [\n"}, ref=None)
        self.assert_only_noted("本地检出的台账不能确认主干进度")
        git(self.code, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.assert_only_noted()
        git(self.code, "rm", "-rq", "ops")
        git(self.code, "commit", "-qm", "test: empty")
        git(self.code, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.assert_only_noted("没有读到 ops/tasks 台账")

    def test_malformed_run_state_does_not_fail_the_check(self):
        (self.runs / "state").mkdir(parents=True)
        (self.runs / "state/B1-02a.json").write_text("{", encoding="utf-8")
        self.assert_only_noted("运行目录解析出错")

    def test_an_exception_from_outside_does_not_fail_the_check(self):
        # A field over csv's limit makes the reader raise while the metrics are collected.
        self.ledger({"ops/tasks/B1-02a.yaml": "id: B1-02a\nstatus: todo\ndeps: []\n",
                     "evidence/acceptance/records.csv": "结果,备注\npass," + "x" * (csv.field_size_limit() + 1) + "\n"})
        self.assert_only_noted("field larger than field limit")
        git(self.code, "rm", "-rq", "evidence")
        git(self.code, "commit", "-qm", "test: readable again")
        git(self.code, "update-ref", "refs/remotes/origin/main", "HEAD")
        for name in ("join_ledger", "note_activity", "inflight_files"):
            with self.subTest(name=name), mock.patch.object(kb, name, side_effect=self.outside(name)):
                self.assert_only_noted("读取其他仓库或运行目录时出错")

    def outside(self, name):
        """Raises when handed something from the neighbours, and works as usual without them."""
        original = getattr(kb, name)

        def run(*args):
            if self.runs in args or name == "join_ledger" and args[1]:
                raise RuntimeError(name)
            return original(*args)
        return run

    def test_a_broken_table_here_still_fails_whatever_the_ledger_says(self):
        self.ledger({"ops/tasks/B1-99a.yaml": "id: B1-99a\nstatus: todo\ndeps: []\n"})
        broken = kb.scan_tables(kb.DOC_DESIGN, kb.DOC_DESIGN.read_text(encoding="utf-8").replace("| 状态 |", "| 情况 |"))
        original = kb.tables
        with mock.patch.object(kb, "tables", side_effect=lambda path: broken if path == kb.DOC_DESIGN else original(path)):
            for join in (kb.join_ledger, self.outside("join_ledger")):
                with mock.patch.object(kb, "join_ledger", join):
                    code, out = self.check()
                self.assertEqual(code, 1, out)
                self.assertEqual([line for line in out.splitlines() if line.startswith("WARN:")],
                                 ["WARN: design/README.md 的素材清单表没有读到（表头应为「# | 事项 | … | 状态」）"])


if __name__ == "__main__":
    unittest.main()
