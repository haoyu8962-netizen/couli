"""Dated copies of couli-runs. Source, copies and settings all live in a temporary tree."""
import contextlib
import importlib.util
import io
import itertools
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("backup_runs", Path(__file__).with_name("backup-runs.py"))
runs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runs)


class Backup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source, self.target = Path(tmp.name) / "运行 记录", Path(tmp.name) / "copies"
        self.write("HANDOFF.md", "hand-off")
        self.write("B3-lane/notices.md", "notices")
        self.write("B3-lane/CT-1/brief.md", "brief")
        self.write("OPS-lane/state.json", "{}")
        seconds = itertools.count()
        clock = mock.patch.object(runs.time, "strftime", lambda _format: f"2026-12-18-{next(seconds):06d}")
        clock.start()
        self.addCleanup(clock.stop)

    def write(self, name, text):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def copy(self):
        with contextlib.redirect_stdout(io.StringIO()):
            runs.backup(self.source, self.target)
        return runs.copies(self.target)

    def names(self, copy):
        return sorted(str(p.relative_to(copy)) for p in copy.rglob("*") if p.is_file())

    def test_an_emptied_or_deleted_record_is_still_in_the_copy_before(self):
        self.copy()
        self.write("B3-lane/notices.md", "")
        (self.source / "HANDOFF.md").unlink()
        first, second = self.copy()
        self.assertEqual((first / "B3-lane/notices.md").read_text(encoding="utf-8"), "notices")
        self.assertEqual((first / "HANDOFF.md").read_text(encoding="utf-8"), "hand-off")
        self.assertEqual((second / "B3-lane/notices.md").read_text(encoding="utf-8"), "")
        self.assertFalse((second / "HANDOFF.md").exists())

    def test_a_record_rewritten_at_the_same_size_and_time_is_copied_again(self):
        before = os.stat(self.source / "OPS-lane/state.json")
        self.copy()
        os.utime(self.write("OPS-lane/state.json", "[]"), ns=(before.st_atime_ns, before.st_mtime_ns))
        first, second = self.copy()
        self.assertEqual((first / "OPS-lane/state.json").read_text(encoding="utf-8"), "{}")
        self.assertEqual((second / "OPS-lane/state.json").read_text(encoding="utf-8"), "[]")

    def test_a_record_moved_back_out_of_a_copy_does_not_tie_the_other_copies_to_it(self):
        self.copy()
        first, second = self.copy()
        (second / "HANDOFF.md").rename(self.source / "HANDOFF.md")
        with open(self.source / "HANDOFF.md", "a", encoding="utf-8") as record:
            record.write(" and more")
        self.assertEqual((first / "HANDOFF.md").read_text(encoding="utf-8"), "hand-off")

    def test_only_written_records_are_copied(self):
        big = "x" * (runs.MAX_BYTES + 1)
        for name in ["clones/a/README.md", "node_modules/x/readme.md", "A/node_modules/readme.md", "A/shot.png", "A/run.pid",
                     "A/B/C/D/deep.md", "A/B/C/deep.json", "checkout/.git/HEAD", "checkout/README.md", ".hidden/note.md"]:
            self.write(name, "x")
        self.write("A/big.txt", big)
        kept = ["A/B/C/note.md", "A/attempts/1/review-codex.json", "A/brief.md.bak-1217", "A/review.json.r1", "HANDOFF.bak-20261006-1935"]
        for name in kept:
            self.write(name, "x")
        for name in ["A/long.md", "usage.jsonl"]:
            self.write(name, big)
        (self.source / "link.md").symlink_to(self.source / "HANDOFF.md")
        self.assertEqual(self.names(self.copy()[0]), sorted(
            kept + ["A/long.md", "usage.jsonl", "B3-lane/CT-1/brief.md", "B3-lane/notices.md", "HANDOFF.md", "OPS-lane/state.json"]))

    def test_records_that_vanish_during_the_copy_do_not_stop_it(self):
        for name in ["a.json", "B3-lane/state.json", "Z-lane/task/brief.md"]:
            self.write(name, "x")
        real = runs.copy_file

        def copy_file(record, copy):
            if record.name == "notices.md":  # everything below comes later in the walk
                shutil.rmtree(self.source / "Z-lane")
                (self.source / "a.json").unlink()
                (self.source / "B3-lane/state.json").unlink()
                (self.source / "OPS-lane/state.json").unlink()
            real(record, copy)

        with mock.patch.object(runs, "copy_file", copy_file):
            only, = self.copy()
        self.assertEqual(self.names(only), ["B3-lane/CT-1/brief.md", "B3-lane/notices.md", "HANDOFF.md"])

    def test_a_pipe_or_an_unreadable_record_does_not_stop_the_copy(self):
        os.mkfifo(self.source / "B3-lane/kick")
        os.chmod(self.write("B3-lane/locked.md", "x"), 0)
        self.write("A-lane/note.md", "x")
        os.chmod(self.source / "A-lane", 0)
        self.addCleanup(os.chmod, self.source / "A-lane", 0o700)
        with contextlib.redirect_stderr(io.StringIO()) as said:
            only, = self.copy()
        self.assertEqual(self.names(only), ["B3-lane/CT-1/brief.md", "B3-lane/notices.md", "HANDOFF.md", "OPS-lane/state.json"])
        self.assertEqual(said.getvalue().count("Left out: "), 2)

    def test_records_are_cloned(self):
        with mock.patch.object(runs.shutil, "copy2", side_effect=AssertionError("copied, not cloned")):
            only, = self.copy()
        self.assertEqual((only / "HANDOFF.md").read_text(encoding="utf-8"), "hand-off")

    def test_another_disk_gets_ordinary_copies(self):
        with mock.patch.object(runs, "clonefile", lambda *_: -1):
            only, = self.copy()
        self.assertEqual((only / "HANDOFF.md").read_text(encoding="utf-8"), "hand-off")

    def test_the_oldest_copies_go_first(self):
        for _ in range(runs.KEEP + 2):
            kept = self.copy()
        self.assertEqual([p.name[-2:] for p in kept], [f"{n:02d}" for n in range(2, runs.KEEP + 2)])

    def test_a_wiped_folder_does_not_push_out_good_copies(self):
        for _ in range(runs.KEEP):
            before = self.copy()
        for name in ["B3-lane/notices.md", "B3-lane/CT-1/brief.md", "OPS-lane/state.json"]:
            (self.source / name).unlink()
        for _ in range(3):
            with self.assertRaisesRegex(SystemExit, "Only 1 records left"):
                self.copy()
        self.assertEqual(runs.copies(self.target), before)
        self.assertEqual(len(list(self.target.glob("*-suspicious"))), 3)

    def test_a_missing_source_is_an_error(self):
        with self.assertRaisesRegex(SystemExit, "Nothing was copied"):
            runs.backup(self.source / "nowhere", self.target)
        self.assertFalse(self.target.exists())

    def test_an_interrupted_run_is_cleared_away_but_not_one_that_is_still_going(self):
        old, running = self.target / "2026-12-16-043000.partial", self.target / "2026-12-18-043000.partial"
        old.mkdir(parents=True)
        running.mkdir()
        os.utime(old, (0, 0))
        self.copy()
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["2026-12-18-000000", running.name])


if __name__ == "__main__":
    unittest.main()
