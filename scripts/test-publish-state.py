"""Publication boundaries. All repositories, generated files and subprocesses live in a temporary tree."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from git_test_support import git, fixture_env, isolate_git as setUpModule


class Ticks:
    """Bound the real watch loop without a background process or a clock dependency."""

    def __init__(self, *steps):
        self.steps = iter(steps)

    def wait(self, _interval):
        step = next(self.steps, None)
        if step is None:
            return True
        step()
        return False


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "docs/brand-integration.md"
        self.source.parent.mkdir()
        self.source.write_text("# Brand\n\nOriginal.\n", encoding="utf-8")
        self.native = self.root / "site/content/context/old.md"
        self.native.parent.mkdir(parents=True)
        self.native.write_text("# Hand written\n", encoding="utf-8")
        proposal = self.root / "docs/proposals/archived.md"
        proposal.parent.mkdir()
        proposal.write_text("# Historical proposal\n", encoding="utf-8")
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("sync-oink-docs.py", "sync-dev-lanes.py", "check-devlog.py", "kanban.py"):
            shutil.copyfile(Path(__file__).with_name(name), scripts / name)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "baseline")
        git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")
        modules = mock.patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)
        for name in ("kanban", "sync_dev_lanes", "check_devlog"):
            sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location("sync_oink_docs", scripts / "sync-oink-docs.py")
        self.sync = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.sync)
        self.opts = self.sync.SyncOptions(lanes=True, fetch=False)

    def watch(self, *steps):
        with mock.patch.object(self.sync, "REFS_POLL_SECONDS", 0), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.sync.watch_sources_loop(self.opts, Ticks(*steps))

    def metadata(self):
        return json.loads(self.sync.MIRROR_DATA.read_text(encoding="utf-8"))

    def brand(self):
        return next(p for p in self.sync.CONTENT_DIR.rglob("*.md") if 'docs/brand-integration.md' in p.read_text(encoding="utf-8")
                    and "source_sha256:" in p.read_text(encoding="utf-8") and p.name != "_index.md").read_text(encoding="utf-8")

    def test_native_paths_are_positive_evidence_pinned_to_the_compared_commit(self):
        state = self.sync.mirror_state()
        with mock.patch.object(self.sync, "remote_main", return_value=None):
            self.sync.write_mirror_data(state)
        self.assertEqual(self.metadata()["native_on_remote"], ["context/old.md"])
        self.assertEqual(self.metadata()["remote"], state.remote)

    def test_check_detects_native_changes_without_writing_and_watcher_recovers(self):
        self.sync.apply_sync(self.opts)
        old = self.sync.MIRROR_DATA.read_bytes()
        page = self.native.with_name("new.md")
        page.write_text("# Only local\n", encoding="utf-8")
        self.assertGreater(self.sync.apply_sync(self.opts, check_only=True)[0], 0)
        self.assertEqual(self.sync.MIRROR_DATA.read_bytes(), old)
        self.watch(lambda: None)
        self.assertEqual(self.metadata()["native_unmerged"], ["context/new.md"])
        self.watch(page.unlink)
        self.assertFalse(self.metadata()["native_unmerged"])
        self.assertEqual(self.sync.apply_sync(self.opts, check_only=True)[0], 0)

    def test_lookup_failure_publishes_unknown_then_retries_without_another_edit(self):
        read = self.sync.git_names
        attempts = []

        def fail_once(*args):
            if args[0] == "ls-tree" and args[-1] == "site/content":
                attempts.append(args)
                if len(attempts) == 1:
                    return None
            return read(*args)

        with mock.patch.object(self.sync, "git_names", side_effect=fail_once):
            self.sync.apply_sync(self.opts)
            self.assertIsNone(self.metadata()["remote"])
            self.watch(lambda: None, lambda: None)
            self.assertEqual(len(attempts), 2)
            self.assertEqual(self.metadata()["native_on_remote"], ["context/old.md"])

    def test_gap_before_first_watch_tick_does_not_hide_an_edit(self):
        self.sync.apply_sync(self.opts)
        self.source.write_text("# Brand\n\nSaved just before the watch loop.\n", encoding="utf-8")
        self.watch(lambda: None)
        self.assertIn("Saved just before", self.brand())
        self.assertIn("mirror_drift:", self.brand())

    def test_drift_and_body_stay_together_if_an_edit_lands_during_render(self):
        compare = self.sync.mirror_state

        def edit_once():
            state = compare()
            if "Original" in self.source.read_text(encoding="utf-8"):
                self.source.write_text("# Brand\n\nUpdated while reading.\n", encoding="utf-8")
            return state

        with mock.patch.object(self.sync, "mirror_state", side_effect=edit_once):
            self.sync.apply_sync(self.opts)
        self.assertIn("Updated while reading", self.brand())
        self.assertIn("mirror_drift:", self.brand())
        self.assertEqual(self.sync.apply_sync(self.opts, check_only=True)[0], 0)

    def test_other_mode_cannot_silently_replace_preview_inputs(self):
        self.sync.apply_sync(self.opts)

        def archive():
            self.sync.apply_sync(self.sync.SyncOptions(include_archive=True, fetch=False))
            self.assertTrue(list(self.sync.CONTENT_DIR.rglob("archived.md")))

        with mock.patch.object(self.sync, "refresh_lanes", return_value=True) as lanes:
            self.watch(archive, lambda: None)
            self.assertFalse(list(self.sync.CONTENT_DIR.rglob("archived.md")))
            self.assertEqual(lanes.call_count, 1)
            self.assertEqual(lanes.call_args.kwargs["opts"], self.opts)
            self.assertFalse(lanes.call_args.kwargs["fetch"])

    def test_profile_is_checked_again_after_a_waiting_editor_gets_the_lock(self):
        self.sync.apply_sync(self.opts)
        lock = self.sync.sync_process_lock
        changed = False

        @contextlib.contextmanager
        def after_production(*args, **kwargs):
            nonlocal changed
            with lock(*args, **kwargs):
                if not changed:
                    # The editor queued a normal sync, then another build published before we got in.
                    changed = True
                    self.sync.apply_sync(self.sync.SyncOptions(include_archive=True, fetch=False), _already_locked=True)
                yield

        with mock.patch.object(self.sync, "sync_process_lock", after_production), \
                mock.patch.object(self.sync, "refresh_lanes", return_value=True) as lanes:
            self.watch(lambda: self.source.write_text("# Edited\n", encoding="utf-8"))
        self.assertTrue(changed)
        self.assertEqual(self.metadata()["profile"], self.sync.sync_profile(self.opts))
        self.assertFalse(list(self.sync.CONTENT_DIR.rglob("archived.md")))
        lanes.assert_called_once_with(fetch=False, opts=self.opts, _already_locked=True)

    def test_native_content_edit_does_not_rebuild_the_mirror(self):
        self.sync.apply_sync(self.opts)
        with mock.patch.object(self.sync, "apply_sync", wraps=self.sync.apply_sync) as apply:
            self.watch(lambda: self.native.write_text("# Revised\n", encoding="utf-8"))
        apply.assert_not_called()

    def test_a_competing_profile_during_lock_conversion_stops_preview(self):
        lock = self.sync.fcntl.flock
        def compete(handle, command):
            if command == self.sync.fcntl.LOCK_SH:
                handle.truncate(0)
                handle.write("other")
                handle.flush()
            lock(handle, command)

        with mock.patch.object(self.sync.fcntl, "flock", compete), self.assertRaises(self.sync.SyncCollisionError):
            with self.sync.preview_profile(self.opts):
                self.fail("an incompatible preview started during lock conversion")

    def test_only_compatible_previews_share_a_directory(self):
        archive = self.sync.SyncOptions(include_archive=True, lanes=True, fetch=False)
        with self.sync.preview_profile(self.opts):
            with self.sync.preview_profile(self.opts):
                with self.assertRaises(self.sync.SyncCollisionError):
                    with self.sync.preview_profile(archive):
                        self.fail("incompatible profiles would keep replacing the same pages")
        with self.sync.preview_profile(archive):
            self.sync.apply_sync(archive)
        check = self.sync.SyncOptions(include_archive=True, fetch=False)
        self.assertEqual(self.sync.apply_sync(check, check_only=True)[0], 0)
        self.assertGreater(self.sync.apply_sync(self.opts, check_only=True)[2], 0)

    def test_changes_while_rendering_are_bounded_and_never_advance_the_watcher(self):
        self.sync.apply_sync(self.opts)
        compare = self.sync.mirror_state
        previous = self.brand()

        def changing():
            state = compare()
            self.source.write_text(self.source.read_text(encoding="utf-8") + "More.\n", encoding="utf-8")
            return state

        with mock.patch.object(self.sync, "mirror_state", side_effect=changing) as called:
            with self.assertRaises(self.sync.SyncCollisionError):
                self.sync.apply_sync(self.opts)
            self.assertEqual(called.call_count, 3)
        self.assertEqual(self.brand(), previous)
        self.watch(lambda: None)
        self.assertIn("More.", self.brand())

    def test_change_of_ref_between_sync_and_watcher_rechecks_native_menu(self):
        added = self.native.with_name("new.md")
        added.write_text("# New", encoding="utf-8")
        self.sync.apply_sync(self.opts)
        self.assertIn("context/new.md", self.metadata()["native_unmerged"])
        git(self.root, "add", "site/content/context/new.md")
        git(self.root, "commit", "-qm", "publish hand-written page")
        git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.watch(lambda: None)
        self.assertIn("context/new.md", self.metadata()["native_on_remote"])

    def test_preparation_queries_only_before_lock_and_standalone_inherits_window(self):
        lanes = self.sync.load_sibling("sync_dev_lanes", "sync-dev-lanes.py")
        board = mock.Mock()
        events = []
        board.fetch.side_effect = lambda: events.append("fetch")

        @contextlib.contextmanager
        def lock():
            events.append("locked")
            yield

        with mock.patch.object(lanes, "source_board", return_value=board), \
                mock.patch.object(lanes, "open_prs", side_effect=lambda *a: events.append("prs")), \
                mock.patch.object(self.sync, "sync_process_lock", side_effect=lock), \
                mock.patch.object(lanes, "collect", return_value={}) as collect, \
                mock.patch.object(lanes, "render", return_value="narrow"), \
                mock.patch.object(lanes, "render_now", return_value="one screen"):
            self.sync.apply_sync(self.sync.SyncOptions(changes_days=1, fetch=False), _already_locked=True)
            lanes.refresh()
            self.assertEqual(events, ["fetch", "prs", "prs", "locked"])
            self.assertEqual(collect.call_args.kwargs["sync_options"].changes_days, 1)
            self.assertIs(collect.call_args.kwargs["prefetched_board"], board)

    def test_overview_writers_contend_on_the_build_lock(self):
        # Use nonblocking flock in the child to test actual interprocess exclusion without racing a timer.
        probe = """
import fcntl, runpy, sys
original = fcntl.flock
def probe(fd, flags):
    try:
        original(fd, flags | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(42)
fcntl.flock = probe
sys.argv = ['scripts/sync-dev-lanes.py', '--no-fetch']
if MODE == 'command':
    runpy.run_path(sys.argv[0], run_name='__main__')
elif MODE == 'thread':
    runpy.run_path(sys.argv[0])['refresh'](fetch=False)
else:
    runpy.run_path(sys.argv[0])['write_page']("stale page")
"""
        env = {**fixture_env(), **{key: str(self.root / "absent")
                                   for key in ("COULI_CODE_REPO", "COULI_RUNS_DIR", "COULI_ORCH_DIR")}}
        for mode in ("command", "thread", "writer"):
            with self.subTest(mode=mode), self.sync.sync_process_lock():
                proc = subprocess.run([sys.executable, "-B", "-c", probe.replace("MODE", repr(mode))],
                                      cwd=self.root, capture_output=True, timeout=15, env=env)
                self.assertEqual(proc.returncode, 42, proc.stderr)
                self.assertFalse(self.sync.LANES_PAGE.exists())


if __name__ == "__main__":
    unittest.main()
