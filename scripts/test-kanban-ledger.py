"""End-to-end ledger, planning and claim tests. Only disposable code and run repositories."""
import importlib.util
import json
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
        self.board.version_at = 0

    def write(self, rel, payload):
        path = self.runs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.board.version_at = 0

    def collect(self):
        return lanes.collect(str(self.code), str(self.runs), str(self.root / "no-orch"), fetch=False)

    def cards(self):
        return {t["id"]: t for t in self.board.get()["tasks"]}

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
        self.board.version_at = 0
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


if __name__ == "__main__":
    unittest.main()
