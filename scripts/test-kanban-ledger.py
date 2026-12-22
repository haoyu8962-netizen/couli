"""End-to-end ledger, planning and claim tests. Only disposable code and run repositories."""
import importlib.util
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from git_test_support import git, isolate_git as setUpModule

SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sync_dev_lanes", SCRIPTS / "sync-dev-lanes.py")
lanes = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanes)
kb = lanes.load_script("kanban", "kanban.py")
START = datetime(2026, 12, 10, 5, tzinfo=timezone.utc)


class Clock(datetime):
    tick = START

    @classmethod
    def now(cls, tz=None):
        return cls.tick.astimezone(tz) if tz else cls.tick.replace(tzinfo=None)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.code, self.runs = self.root / "code", self.root / "runs"
        self.code.mkdir()
        self.runs.mkdir()
        git(self.code, "init", "-q", "-b", "main")
        Clock.tick = START
        self.board = kb.Board(self.code, self.runs, True)
        for patch in (mock.patch.object(kb, "datetime", Clock), mock.patch.object(kb, "DOCS", kb.Docs()),
                      mock.patch.dict(lanes.BOARDS, {(str(self.code), str(self.runs)): self.board}),
                      mock.patch.object(lanes, "site_urls", return_value={}),
                      mock.patch.object(lanes, "doc_health", return_value={"error": None, "findings": [], "dated": []})):
            patch.start()
            self.addCleanup(patch.stop)

    def task(self, name, deps="[]", status="todo"):
        dest = self.code / "ops/tasks" / (name + ".yaml")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"id: {name}\ntitle: '测试 #123' # 备注\ntype: impl\nstatus: {status}\ndeps: {deps}\n",
                        encoding="utf-8")

    def commit(self, title="test: update synthetic ledger"):
        git(self.code, "add", ".")
        git(self.code, "commit", "--allow-empty", "-qm", title)
        git(self.code, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.board.version_value = None

    def write(self, rel, payload):
        path = self.runs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.board.version_value = None

    def collect(self):
        return lanes.collect(str(self.code), str(self.runs), str(self.root / "no-orch"), fetch=False)

    def cards(self):
        return {t["id"]: t for t in self.board.get()["tasks"]}

    def test_missing_ledger_never_implies_none_in_progress_or_late(self):
        data = self.board.get()
        self.assertFalse(data["sources"]["ledger"]["available"])
        self.assertFalse(any(t["behind"] for t in data["tasks"]))
        self.assertEqual(self.cards()["CT-01"]["state"], "unknown")
        self.assertIsNone(self.cards()["CT-01"]["split_count"])
        self.assertTrue(all(row["covered"] is None for row in data["lines"]))
        page = lanes.render(self.collect())
        for phrase in ("现在没有会话认领任务", "没有待开工的任务", "没有功能提交合并", "台账子任务已合并"):
            self.assertNotIn(phrase, page)
        self.assertIn("开发状态未知", page)

    def test_read_failure_is_unknown_and_recovers_on_same_code_commit(self):
        self.task("DSX-02a", status="done")
        self.commit()
        original = kb.git
        def fail(repo, *args, **kwargs):
            if repo == self.code and args[0] == "cat-file":
                return None
            return original(repo, *args, **kwargs)
        with mock.patch.object(kb, "git", side_effect=fail):
            broken = self.board.get()
            self.assertFalse(broken["sources"]["ledger"]["available"])
            self.assertTrue(broken["sources"]["ledger"]["repo_available"])
            self.assertIn("读取失败", str(broken["warnings"]))
            fix = next(d for d in broken["planning"]["dimensions"] if d["key"] == "design_fix")
            self.assertIsNone(fix["pct"])
            self.assertFalse(fix["buckets"])
            line = next(row for row in kb.report(broken) if "设计标准整改（" in row)
            self.assertIn("未知", line)
            self.assertNotIn("已有拆分均合并", line)
            self.assertIn("开发状态未知", lanes.render(self.collect()))
        restored = self.board.get()
        self.assertTrue(restored["sources"]["ledger"]["available"])
        self.assertEqual(self.cards()["DSX-02"]["state"], "merged")
        fix = next(d for d in restored["planning"]["dimensions"] if d["key"] == "design_fix")
        self.assertIsNotNone(fix["pct"])
        self.assertGreater(fix["buckets"]["done"], 0)

    def test_missing_runs_or_history_suppresses_recommendation_and_empty_claims(self):
        self.task("B1-01a")
        self.commit()
        self.runs.rmdir()
        data = self.collect()
        self.assertFalse(data["todo"][0]["ready"])
        self.assertNotIn("现在没有会话认领任务", lanes.render(data))
        self.assertNotIn("可开工", lanes.render(data))
        self.assertIn("在途情况未知", lanes.render(data))
        self.runs.mkdir()
        self.board.version_value = None
        self.assertTrue(self.collect()["todo"][0]["ready"])
        original = kb.git_text
        def fail(repo, *args, **kwargs):
            if repo == self.code and args[0] == "log" and "-1" not in args:
                return None
            return original(repo, *args, **kwargs)
        self.board.cached_version = None
        with mock.patch.object(kb, "git_text", side_effect=fail):
            data = self.collect()
            self.assertFalse(data["todo"][0]["ready"])
            self.assertIn("合并情况未知", lanes.render(data))
            self.assertNotIn("没有功能提交合并", lanes.render(data))

    def test_bad_run_state_cannot_make_a_claim_available(self):
        self.task("B1-01a")
        self.commit()
        self.write("state/B1-01a.json", ["not a state"])
        data = self.collect()
        self.assertFalse(data["runs_available"])
        self.assertFalse(data["todo"][0]["ready"])
        self.assertIn("待开工 未知", lanes.count_summary(data))
        self.assertIn("认领或合并情况待核实", lanes.render(data))
        self.assertNotIn("0 个依赖已齐", lanes.render(data))
        unavailable = self.board.get()
        self.assertEqual(unavailable["version"], self.board.version())
        for _ in range(3):
            self.board.version_value = None
            self.assertIs(self.board.get(), unavailable)
        self.write("state/B1-01a.json", {"state": "doing"})
        self.assertEqual(self.collect()["running"][0]["id"], "B1-01a")
        self.assertNotEqual(self.board.get()["version"], unavailable["version"])

    def test_empty_state_file_caches_unknown_until_file_changes(self):
        self.task("B1-01a")
        self.commit()
        path = self.runs / "state/B1-01a.json"
        path.parent.mkdir()
        path.touch()
        with mock.patch.object(kb, "build", wraps=kb.build) as build:
            for _ in range(4):
                self.board.version_value = None
                board = self.board.get()
                self.assertEqual(board["version"], self.board.version())
                self.assertFalse(board["sources"]["runs"]["available"])
            self.assertEqual(build.call_count, 1)
            self.write("state/B1-01a.json", {"state": "doing"})
            self.assertTrue(self.board.get()["sources"]["runs"]["available"])
            self.assertEqual(build.call_count, 2)

    def test_same_session_with_a_fresh_heartbeat_is_not_offered_for_takeover(self):
        self.write("state/B1-01a.json", {"state": "doing", "owner_session": "current",
                                        "lease_until": (START - timedelta(minutes=1)).isoformat()})
        self.write("claims/B1-01a/holder.json", {"session": "current", "heartbeat_at": START.isoformat()})
        item = kb.read_inflight(self.runs)["B1-01a"]
        self.assertFalse(item["expired"])
        self.assertNotIn("接手", item["step"])

    def test_documentary_states_never_prove_code_merged(self):
        self.task("B1-01a", status="done")
        self.commit()
        cards = self.cards()
        self.assertEqual(cards["CT-12"]["state"], "standing")
        for name in ("DETAIL-V3-WB", "DSX-117", "DSX-01"):
            self.assertEqual(cards[name]["state"], "documented")
            self.assertEqual(cards[name]["merged_count"], 0)
        self.assertEqual(cards["B1-01"]["state"], "merged")

    def test_effective_splits_exclude_void_history_in_counts_and_coverage(self):
        self.task("B2-01a", status="done")
        self.task("B2-01b", status="void")
        self.task("B2-02a", status="void")
        self.task("B1-01a")
        self.commit()
        data = self.board.get()
        cards = self.cards()
        self.assertEqual((cards["B2-01"]["split_count"], cards["B2-01"]["merged_count"]), (1, 1))
        self.assertEqual(len(cards["B2-01"]["ledger"]), 2)
        self.assertEqual(cards["B2-02"]["split_count"], 0)
        lines = {row["id"]: row for row in data["lines"]}
        self.assertEqual((lines["B1"]["covered"], lines["B1"]["started"]), (1, 0))
        self.assertEqual((lines["B2"]["covered"], lines["B2"]["started"]), (1, 1))
        self.assertEqual((lines["CT"]["covered"], lines["CT"]["started"]), (0, 0))
        self.assertEqual(data["planning"]["headline"][-1]["value"], "2")

    def test_ds_updates_follow_effective_ledger_and_preserve_document_fallback(self):
        def dimension():
            return next(d for d in self.board.get()["planning"]["dimensions"] if d["key"] == "design_fix")
        self.task("DSX-02a")
        self.commit()
        initial = dimension()["buckets"]
        self.task("DSX-02a", status="done")
        self.commit()
        final = dimension()
        self.assertEqual(final["buckets"]["done"], initial["done"] + 1)
        self.assertEqual(final["buckets"]["open"], initial["open"] - 1)
        self.assertIn("验收", final["note"])
        self.assertEqual(self.cards()["DSX-01"]["state"], "documented")

    def test_legal_comment_and_sequence_forms_never_drop_or_split_a_dependency(self):
        self.task("B1-01a")
        for suffix, raw in zip("abcd", ("\n- B1-01a", "# list\n  - 'B1-01a'  # first",
                                      '[B1-01a] # first', '["B1-01a"] # first')):
            self.task("B1-02" + suffix, raw)
        self.commit()
        todos = {item["id"]: item for item in self.collect()["todo"]}
        for suffix in "abcd":
            item = todos["B1-02" + suffix]
            self.assertEqual(item["title"], "测试 #123")
            self.assertEqual([dep["id"] for dep in item["deps"]], ["B1-01a"])
            self.assertFalse(item["ready"])

    def test_invalid_deps_warn_without_blocking_unrelated_rows(self):
        self.task("B1-01a")
        for suffix, raw in zip("abcde", ("1", "B1-01a", "[1]", "{bad: 1}", "[B1-01a")):
            self.task("B1-02" + suffix, raw)
        self.commit()
        data = self.collect()
        self.assertIn("CT-01", self.cards())
        self.assertEqual([item["id"] for item in data["todo"] if item["ready"]], ["B1-01a"])
        for suffix in "abcde":
            self.assertIn("ops/tasks/B1-02" + suffix + ".yaml", str(data["warnings"]))
        self.assertIn("依赖格式", lanes.render(data))

    def test_titles_agree_with_dependencies_and_void_has_priority(self):
        for name in ("B3-03t", "DSX-03a", "B3-03v"):
            self.task(name)
        self.task("B3-03u", status="void")
        self.task("B3-04a", "[B3-03t, DSX-03a]")
        for title in ("feat(agent): B3-03t example (#111)", "DSX-03a: example (#112)",
                      "fix: B3-03u example (#113)", "chore(ops): B3-03v update (#114)"):
            self.commit(title)
        todos = {item["id"]: item for item in self.collect()["todo"]}
        self.assertEqual(set(todos), {"B3-03v", "B3-04a"})
        self.assertTrue(todos["B3-04a"]["ready"])
        sub = {e["id"]: e for e in self.cards()["B3-03"]["ledger"]}
        self.assertEqual(sub["B3-03t"]["pr"], 111)
        self.assertEqual(sub["B3-03u"]["state"], "void")

    def test_cancelled_parent_does_not_spawn_actionable_work(self):
        self.task("B1-21a")
        self.commit()
        data = self.collect()
        self.assertEqual(self.cards()["B1-21"]["state"], "void")
        self.assertFalse(any(t["ready"] for t in data["todo"]))
        self.assertTrue(any("B1-21a" in s and "作废" in s for s in data["warnings"]))

    def test_orphan_merges_satisfy_dependencies_and_claims_remain_visible(self):
        self.task("QA-99a")
        self.task("QA-99b")
        self.task("QA-99c")
        self.task("B3-03u", "[QA-99a]")
        self.write("state/QA-99b.json", {"state": "doing", "owner_session": "test"})
        self.commit("QA-99a: merged (#7)")
        data = self.collect()
        self.assertEqual([t["id"] for t in data["todo"] if t["ready"]], ["B3-03u"])
        self.assertIn("QA-99b", [t["id"] for t in data["running"]])
        page = lanes.render(data)
        self.assertIn("未归组", page)
        self.assertNotIn("现在没有会话认领任务", page)

    def test_state_only_lease_expiry_invalidates_cache(self):
        self.task("B1-13o")
        self.commit()
        self.write("state/B1-13o.json", {"state": "doing", "owner_session": "test",
                                        "lease_until": (START + timedelta(minutes=1)).isoformat()})
        before = self.board.get()
        self.assertFalse(self.collect()["running"][0]["expired"])
        Clock.tick += timedelta(minutes=2)
        self.board.version_value = None
        self.assertNotEqual(before["version"], self.board.get()["version"])
        self.assertIn("过期", self.cards()["B1-13"]["ledger"][0]["step"])
        self.assertTrue(self.collect()["running"][0]["expired"])

    def test_fresh_claim_does_not_inherit_previous_owners_expiry(self):
        self.task("QA-05a")
        self.commit()
        self.write("state/QA-05a.json", {"state": "doing", "owner_session": "earlier",
                                        "lease_until": (START - timedelta(minutes=1)).isoformat()})
        self.write("claims/QA-05a/holder.json", {"session": "current", "acquired_at": START.isoformat(),
                                                "heartbeat_at": START.isoformat()})
        item = self.collect()["running"][0]
        self.assertEqual((item["session"], item["expired"]), ("current", False))
        self.assertNotIn("接手", item["step"])
        self.assertNotIn("实现中", item["step"])

    def test_ambiguous_handoff_is_not_an_invitation_to_take_over(self):
        self.write("state/B1-01a.json", {"state": "doing", "owner_session": "newer",
                                        "lease_until": (START + timedelta(minutes=1)).isoformat()})
        old = (START - timedelta(hours=1)).isoformat()
        self.write("claims/B1-01a/holder.json", {"session": "earlier", "acquired_at": old, "heartbeat_at": old})
        item = kb.read_inflight(self.runs)["B1-01a"]
        self.assertFalse(item["expired"])
        self.assertIn("待核实", item["step"])
        self.assertIsNone(item["session"])

    def client(self, folder, *titles):
        repo = self.root / folder
        if not repo.is_dir():
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
        for title in titles:
            git(repo, "commit", "--allow-empty", "-qm", title)
        git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.board.client_refs_at = self.board.version_value = None

    def test_client_tasks_follow_the_commits_on_the_client_mains(self):
        self.task("B1-13a", status="done")
        self.commit()
        self.client("rebate-ios", "feat: APP-06a search", "feat(me): APP-12w-a settings", "test(guards): APP-16 first",
                    "fix: B3 keeps the order of APP-18 rows", "feat: FU-APP-19 x", "feat: APP-2001 x")
        self.client("rebate-android", "feat: APP-06a search", "docs: APP-12 notes", "feat: APP-22 sdk")
        self.client("rebate-harmony", "feat: APP-05a login", "feat(trade): late token (HM-17 (c), D10-1)")
        cards = self.cards()
        state = {name: cards[name]["state"] for name in
                 ("APP-06", "APP-12", "APP-16", "APP-18", "APP-19", "APP-20", "APP-22", "HM-05", "HM-17", "HM-12")}
        self.assertEqual(state, {
            "APP-06": "landed", "APP-12": "in_progress",                  # on both platforms; on iOS only
            "APP-16": "planned", "APP-18": "planned",                     # tests alone; named in passing
            "APP-19": "planned", "APP-20": "planned",                     # part of another id
            "APP-22": "landed",                                           # an Android-only task needs no iOS code
            "HM-05": "landed", "HM-17": "landed", "HM-12": "planned"})     # through "同 APP-05～07"; in brackets
        self.assertIn("Android 端主干没有查到", cards["APP-12"]["note"])
        self.assertIn("有没有做完要看验收记录", cards["APP-06"]["note"])
        self.assertNotIn("client", cards["B1-13"])
        line = next(row for row in self.collect()["lines"] if row["id"] == "APP")
        self.assertEqual((line["merged"], line["landed"], line["in_progress"]), (0, 2, 1))

    def test_new_client_commit_is_picked_up_and_a_missing_repository_is_unknown(self):
        self.task("B1-13a", status="done")
        self.commit()
        self.client("rebate-ios", "feat: APP-06a search")
        self.client("rebate-harmony", "chore: start")
        cards = self.cards()
        self.assertEqual((cards["APP-06"]["state"], cards["APP-15"]["state"], cards["HM-05"]["state"]),
                         ("in_progress", "unknown", "planned"))
        self.assertIn("没有读到 Android 端的仓库", cards["APP-06"]["note"])
        self.assertTrue(any("rebate-android" in note for note in self.board.get()["notes"]))
        page = lanes.render(self.collect())
        self.assertIn("没有读到 Android 端的仓库", page)
        self.client("rebate-android", "feat: APP-06a search")
        self.assertEqual(self.cards()["APP-06"]["state"], "landed")
        self.assertNotIn("没有读到 Android 端的仓库", lanes.render(self.collect()))

    def test_expired_claim_with_a_run_directory_still_written_to_is_not_offered(self):
        self.task("B1-26a")
        self.task("B2-03l")
        self.commit()
        beat = (START - timedelta(hours=1)).isoformat()
        for name, minutes in (("B1-26a", 40), ("B2-03l", 4000)):
            self.write(f"claims/{name}/holder.json", {"session": "chain", "acquired_at": beat, "heartbeat_at": beat})
            self.write(f"{name}/impl.log", "{}")
            stamp = (START - timedelta(minutes=minutes)).timestamp()
            os.utime(self.runs / name / "impl.log", (stamp, stamp))
        running = {row["id"]: row for row in self.collect()["running"]}
        self.assertEqual([(running[name]["expired"], running[name]["active"]) for name in ("B1-26a", "B2-03l")],
                         [(True, True), (True, False)])
        self.assertNotIn("其他会话可接手", running["B1-26a"]["step"])
        self.assertIn("其他会话可接手", running["B2-03l"]["step"])
        page = lanes.render(self.collect())
        self.assertIn("**在途任务 2 个**，其中 1 个认领过期但仍有运行记录，1 个认领已过期且近 90 分钟没有运行记录。", page)
        self.assertNotIn("没有人在做", page)
        Clock.tick += timedelta(minutes=60)                # nothing more was written: the hint has to lapse by itself
        self.board.version_value = None
        self.assertEqual([row["active"] for row in self.collect()["running"]], [False, False])


if __name__ == "__main__":
    unittest.main()
