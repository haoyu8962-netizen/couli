"""Git source selection and failure recovery, entirely in temporary repositories."""
import contextlib
import importlib.util
import io
import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from git_test_support import git, fixture_env, isolate_git as setUpModule


def load():
    path = Path(__file__).with_name("sync-oink-docs.py")
    spec = importlib.util.spec_from_file_location("sync_oink_docs", path)
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync = load()
kb = sync.load_sibling("kanban", "kanban.py")
lanes = sync.load_sibling("sync_dev_lanes", "sync-dev-lanes.py")
ORIGIN = "refs/remotes/origin/main"


class SourceState(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root / "plan"
        self.plan.mkdir()
        git(self.plan, "init", "-q", "-b", "main")
        self.file = self.plan / "docs/changes/20261101-active.md"
        self.file.parent.mkdir(parents=True)
        self.file.write_text("# Start\n", encoding="utf-8")
        self.a = self.commit("start")
        self.repo = kb.Repo(self.plan)
        git(self.plan, "update-ref", ORIGIN, self.a)
        for key, path in (("REPO_ROOT", self.plan), ("CONTENT_DIR", self.plan / "site/content")):
            patch = mock.patch.object(sync, key, path)
            patch.start()
            self.addCleanup(patch.stop)

    def commit(self, msg, when="2026-10-01T03:00:00+0000"):
        git(self.plan, "add", ".")
        env = dict(fixture_env(), GIT_COMMITTER_DATE=when, GIT_AUTHOR_DATE=when)
        subprocess.run(["git", "-C", str(self.plan), "-c", "user.name=fixture", "-c", "user.email=t@example.invalid",
                        "commit", "--allow-empty", "-qm", msg], check=True, env=env)
        return git(self.plan, "rev-parse", "HEAD")

    def test_descendant_wins_even_with_equal_or_skewed_timestamps(self):
        git(self.plan, "update-ref", kb.FETCH_REF, self.a)
        for when in ("2026-10-01T03:00:00+0000", "2026-09-30T03:00:00+0000"):
            b = self.commit("later", when)
            git(self.plan, "update-ref", ORIGIN, b)
            self.assertEqual(self.repo.ref()[1], b)
            self.assertEqual(sync.remote_main(), b)
            git(self.plan, "update-ref", kb.FETCH_REF, b)
            git(self.plan, "update-ref", ORIGIN, self.a)
            self.assertEqual(sync.remote_main(), b)
            git(self.plan, "update-ref", kb.FETCH_REF, self.a)

    def test_divergence_without_a_verified_fetch_does_not_choose_by_clock(self):
        left = self.commit("first")
        git(self.plan, "update-ref", ORIGIN, left)
        git(self.plan, "switch", "-q", "-c", "fork", self.a)
        right = self.commit("second")
        git(self.plan, "update-ref", kb.FETCH_REF, right)
        self.assertIsNone(sync.remote_main())
        self.assertEqual(self.repo.ref()[0], "HEAD")
        git(self.plan, "remote", "add", "origin", str(self.plan))
        git(self.plan, "branch", "-f", "main", right)
        self.assertTrue(self.repo.fetch())
        self.assertEqual(self.repo.ref()[1], right)
        self.assertEqual(sync.remote_main(), right)

    def test_spec_ref_distinguishes_both_directions_and_divergence(self):
        b = self.commit("ahead")
        git(self.plan, "switch", "-q", "-c", "fork", self.a)
        c = self.commit("other")
        with mock.patch.object(kb, "ROOT", self.plan):
            for spec, plan, expected in ((self.a, self.a, (0, 0)), (b, self.a, (1, 0)),
                                         (self.a, b, (0, 1)), (b, c, (1, 1)), ("1"*40, b, (None, None))):
                (self.plan / "SPEC_REF").write_text(spec + "\n", encoding="utf-8")
                self.commit("pin")
                item = kb.code_metrics(self.repo, "HEAD", plan)["spec_ref"]
                self.assertEqual((item.get("ahead"), item.get("behind")), expected)

    def test_failed_planning_read_is_retried_on_the_same_version(self):
        board = kb.Board(self.root / "absent", self.root / "runs", False)
        with mock.patch.object(kb, "DOCS", kb.Docs()), mock.patch.object(board, "version", return_value="v"), \
                mock.patch.object(board.plan, "ref", return_value=(ORIGIN, self.a, 1)), \
                mock.patch.object(board.plan, "files", side_effect=[{}, {"规划/a.md": "ok"}]) as reads, \
                mock.patch.object(kb, "build", side_effect=lambda *_: {"warnings": [], "version": "v"}):
            self.assertTrue(board.get()["warnings"])
            self.assertFalse(board.get()["warnings"])
            self.assertEqual(reads.call_count, 2)
            self.assertEqual(kb.DOCS.commit, self.a)

    def test_partial_or_truncated_batch_is_not_a_complete_read(self):
        with mock.patch.object(kb, "git", side_effect=[b"docs/a.md\0docs/b.md\0", b"abc blob 3\none\ndef blob 70\ntwo"]):
            self.assertFalse(self.repo.files(self.a, "docs"))

    def test_failed_second_comparison_never_clears_warning(self):
        self.file.write_text("local\n", encoding="utf-8")
        path = self.file.relative_to(self.plan).as_posix()
        self.assertIn(path, sync.mirror_state().unmerged)
        original = sync.git_names
        for fail_at in (2, 3):
            calls = []
            def fail(*args):
                if args[0] == "diff":
                    calls.append(args)
                    if len(calls) == fail_at:
                        return None
                return original(*args)
            with mock.patch.object(sync, "git_names", side_effect=fail):
                state = sync.mirror_state()
            self.assertFalse(state.known)
            self.assertIn("无法核对", sync.mirror_page_note(path, state)[0])
        self.assertTrue(sync.mirror_state().known)

    def test_unverified_mirror_never_enables_native_edit_links(self):
        native = sync.CONTENT_DIR / "devlog/notes/new.md"
        native.parent.mkdir(parents=True)
        native.write_text("local only\n", encoding="utf-8")
        self.file.write_text("local revision\n", encoding="utf-8")
        metadata = self.root / "mirror.json"
        original = sync.git_names
        for fail_at in (2, 3, None):
            calls = []

            def fail(*args):
                if args[0] == "diff":
                    calls.append(args)
                    if len(calls) == fail_at:
                        return None
                return original(*args)

            with self.subTest(fail_at=fail_at), mock.patch.object(sync, "git_names", side_effect=fail), \
                    mock.patch.object(sync, "MIRROR_DATA", metadata):
                sync.write_mirror_data(sync.mirror_state())
                published = json.loads(metadata.read_text(encoding="utf-8"))
                if fail_at is not None:
                    self.assertIsNone(published["remote"])
                else:
                    self.assertEqual(published["remote"], self.a[:7])
                    self.assertIn("devlog/notes/new.md", published["native_unmerged"])

    def test_single_sync_publishes_new_and_changed_pages_before_lanes_and_build(self):
        source = self.file.relative_to(self.plan).as_posix()
        events = []

        def overview(**kwargs):
            events.append(("lanes", source in lanes.site_urls(kwargs["opts"])))
            return True

        for extra in ([], ["--build"]):
            self.file.write_text("# Version %s\n" % len(extra), encoding="utf-8")
            sha = self.commit("change")
            git(self.plan, "update-ref", ORIGIN, sha)
            events.clear()
            with self.subTest(extra=extra), mock.patch.object(sys, "argv", ["sync", "--no-fetch", *extra]), \
                    mock.patch.object(sync, "refresh_lanes", side_effect=overview), \
                    mock.patch.object(sync, "run_build", side_effect=lambda: events.append("build") or 0), \
                    mock.patch.object(sync, "LOCK_FILE", self.root / "sync.lock"), \
                    mock.patch.object(sync, "MIRROR_DATA", self.root / "mirror.json"), \
                    mock.patch.object(sync, "SYNCED_ASSETS_DIR", self.root / "assets"), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sync.main(), 0)
                self.assertEqual(events, [("lanes", True)] + (["build"] if extra else []))

    def test_standalone_lanes_only_link_content_already_mirrored(self):
        options = sync.SyncOptions(fetch=False)
        name = self.file.relative_to(self.plan).as_posix()
        self.assertNotIn(name, lanes.site_urls(options))
        pages = sync.build_target_files(options)[0]
        for rel, content in pages.items():
            dest = sync.CONTENT_DIR / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
        self.assertIn(name, lanes.site_urls(options))
        self.file.write_text("new version\n", encoding="utf-8")
        self.assertNotIn(name, lanes.site_urls(options))

    def test_failed_fetch_cannot_claim_to_have_verified_the_remote(self):
        page = self.root / "lanes.md"
        page.touch()
        text = io.StringIO()
        with mock.patch.object(lanes, "PAGE", page), mock.patch.object(kb, "ROOT", self.plan), \
                mock.patch.object(sys, "argv", ["lanes", "--check"]), contextlib.redirect_stdout(text):
            code = lanes.main()
        self.assertNotEqual(code, 0)
        self.assertIn("拉取失败", text.getvalue())
        self.assertIn(self.a[:7], text.getvalue())
        self.assertNotIn("与远端主干一致", text.getvalue())

    def test_link_check_and_overview_use_the_selected_window_and_outputs(self):
        lint = lanes.load_script("check_devlog", "check-devlog.py")
        other = self.file.with_name("20261108-latest.md")
        other.write_text("# New\n", encoding="utf-8")
        name = self.file.relative_to(self.plan).as_posix()
        selected = next(sp for sp in sync.collect_doc_specs(sync.SyncOptions())[0] if sp.source_rel == name)
        old = sync.target_to_url(selected.target_rel)
        page = lint.parse_page("devlog/example.md", "---\ntitle: Test\n---\n[older](" + old + ")\n"
                               "[pack](/plan/llms-full.txt)\n[proposal](/decisions/proposals/)\n")
        stale = sync.CONTENT_DIR / "decisions/proposals/_index.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("# An obsolete generated section\n", encoding="utf-8")
        with mock.patch.object(lint, "CONTENT", sync.CONTENT_DIR), mock.patch.object(lint, "load_pages", return_value=[page]), \
                mock.patch.object(kb, "ROOT", self.plan), mock.patch.object(kb, "sibling", return_value=self.root / "absent"):
            for opts, count in ((sync.SyncOptions(changes_days=1), 3), (sync.SyncOptions(), 2),
                                (sync.SyncOptions(include_archive=True), 0)):
                with self.subTest(opts=opts):
                    docs = lanes.doc_health(sync_options=opts)
                    self.assertIsNone(docs["error"])
                    links = [f for f in docs["findings"] if f["check"] == "link" and f["level"] == "ERROR"]
                    self.assertEqual(len(links), count, links)
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(sync.lint_pages(opts), count)

    def test_overview_knows_whether_the_build_includes_drafts(self):
        lint = lanes.load_script("check_devlog", "check-devlog.py")
        draft = lint.parse_page("devlog/20261105-draft.md", "---\ntitle: 未发布\ndraft: TRUE\n---\n")
        live = lint.parse_page("devlog/20261105-live.md", "---\ntitle: 已发布\n---\n")
        with mock.patch.object(lint, "load_pages", return_value=[draft, live]), \
                mock.patch.object(lint, "gather_facts", return_value=lint.Facts()):
            for preview in (False, True):
                docs = lanes.doc_health(sync_options=sync.SyncOptions(lanes=preview))
                self.assertIsNone(docs["error"])
                by_title = {item["title"]: item for item in docs["dated"]}
                self.assertTrue(by_title["未发布"]["draft"])
                self.assertTrue(by_title["已发布"]["url"])
                self.assertEqual(bool(by_title["未发布"]["url"]), preview)
                issues = [row for row in docs["findings"] if row["path"] == draft.rel]
                self.assertTrue(issues)
                self.assertTrue(all(bool(row["url"]) == preview for row in issues))

    def test_overview_keeps_unpublished_paths_but_omits_dead_links(self):
        lint = lanes.load_script("check_devlog", "check-devlog.py")
        rows = {"future": "publishDate:\n  2099-01-01", "past": "expiryDate:\n  2000-01-01",
                "cascade": "cascade:\n  date: 2099-01-01", "draft": "draft:\n  true",
                "cascadedraft": "cascade:\n  draft: true", "published": "draft:\n  false",
                "alias": "date: 2026-11-05\nlastmod:\n  &d 2099-01-01\npublishDate: *d",
                "override": "cascade:\n  params:\n    publishDate: 2099-01-01\n  publishDate: 2026-01-01",
                "overridehidden": "cascade:\n  params:\n    draft: true\n  draft: false",
                "overridevisible": "cascade:\n- params:\n    date: 2000-01-01\n  date: 2099-01-01"}
        pages = [lint.parse_page(f"devlog/20261105-{name}.md", f"---\ntitle: {name}\n{front}\n---\n")
                 for name, front in rows.items()]
        with mock.patch.object(lint, "load_pages", return_value=pages), \
                mock.patch.object(lint, "gather_facts", return_value=lint.Facts()):
            for preview in (False, True):
                docs = lanes.doc_health(sync_options=sync.SyncOptions(lanes=preview))
                self.assertIsNone(docs["error"])
                visible = {row["title"] for row in docs["dated"] if row["url"]}
                expected = {"published", "overridevisible"}
                if preview:
                    expected.update(("draft", "cascadedraft", "overridehidden"))
                self.assertEqual(visible, expected)
                self.assertFalse(any(row["url"] and "future" in row["url"] for row in docs["findings"]))

    def test_overview_checks_current_headings_only_once_even_with_stale_disk_copy(self):
        lint = lanes.load_script("check_devlog", "check-devlog.py")
        reader = lint.parse_page("context/reader.md", "---\ntitle: Reader\n---\n"
                                 "[current](/devlog/lanes/#current) [outdated](/devlog/lanes/#old)\n")
        path = sync.CONTENT_DIR / "devlog/lanes.md"
        path.parent.mkdir(parents=True)
        path.write_text("## Before {#old}\n", encoding="utf-8")
        render = mock.Mock(return_value="## Now {#current}\n")
        with mock.patch.object(lint, "CONTENT", sync.CONTENT_DIR), \
                mock.patch.object(lint, "load_pages", return_value=[reader]), \
                mock.patch.object(lint, "gather_facts", return_value=lint.Facts()):
            docs = lanes.doc_health(overview=render)
        self.assertIsNone(docs["error"])
        render.assert_called_once_with()
        links = [f["message"] for f in docs["findings"] if f["check"] == "link"]
        self.assertEqual(links, ["目标页没有这个锚点：/devlog/lanes/#old"])

    def test_the_overview_gets_the_options_of_the_running_sync(self):
        """Without them it checks and links pages this build is about to delete (F43)."""
        options = sync.SyncOptions(changes_days=3)
        fake = mock.Mock()
        fake.refresh.return_value = (False, {})
        fake.count_summary.return_value = ""
        with mock.patch.object(sync, "load_sibling", return_value=fake):
            self.assertTrue(sync.refresh_lanes(fetch=False, quiet=True, opts=options, prefetched_board="board"))
        self.assertIs(options, fake.refresh.call_args.kwargs["sync_options"])
        self.assertEqual("board", fake.refresh.call_args.kwargs["prefetched_board"])

    def test_lint_uses_selected_engineering_repository(self):
        lint = lanes.load_script("check_devlog", "check-devlog.py")
        with mock.patch.object(lint, "gather_facts", side_effect=ValueError("stop here")) as facts:
            lanes.doc_health("selected")
        facts.assert_called_once_with(code_repo="selected", sync_options=None)


if __name__ == "__main__":
    unittest.main()
