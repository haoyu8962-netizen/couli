#!/usr/bin/env python3
"""Exercise each Git fixture in a child process with a disposable caller repository."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from git_test_support import clone_repo, fixture_env, git

SCRIPTS = Path(__file__).resolve().parent


class GitIsolationTests(unittest.TestCase):
    def test_fixture_does_not_inherit_caller_repo_or_git_config(self):
        for script, test, use_index in [
            ("check-devlog", "RunTests.test_only_the_new_numbering_counts_as_merged", False),
            ("sync-oink-docs", "SyncOinkDocsTests.test_mirror_state_tells_behind_from_unmerged", True),
            ("sync-dev-lanes", "BaselineTests.test_level_checkout_reports_no_drift", True),
            ("sync-dev-lanes", "CollectTests.test_lines_recent_merges_and_dependencies", True),
        ]:
            with self.subTest(test=test), tempfile.TemporaryDirectory() as temp:
                caller = Path(temp).resolve()
                git(caller, "init", "-q", "-b", "main")
                git(caller, "commit", "-q", "--allow-empty", "-m", "initial")
                (caller / "staged.txt").write_text("caller only", encoding="utf-8")
                git(caller, "add", "staged.txt")
                head = git(caller, "rev-parse", "HEAD")
                index = git(caller, "ls-files", "--stage")
                env = dict(fixture_env(), GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="clone.defaultRemoteName",
                           GIT_CONFIG_VALUE_0="upstream")
                if use_index:
                    env["GIT_INDEX_FILE"] = str(caller / ".git" / "index")
                else:
                    env.update(GIT_DIR=str(caller / ".git"), GIT_WORK_TREE=str(caller))
                result = subprocess.run([sys.executable, "-B", str(SCRIPTS / f"test-{script}.py"), test],
                                        cwd=caller, env=env, capture_output=True, text=True)
                self.assertEqual(git(caller, "rev-parse", "HEAD"), head)
                self.assertEqual(git(caller, "ls-files", "--stage"), index)
                self.assertTrue(git(caller, "write-tree"))
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_setting_in_the_home_folder_does_not_reach_the_fixtures(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            (home / ".gitconfig").write_text("[clone]\n\tdefaultRemoteName = upstream\n[init]\n\tdefaultBranch = odd\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"HOME": str(home)}):
                git(home, "init", "-q", "plain")
                self.assertNotEqual("refs/heads/odd", git(home / "plain", "symbolic-ref", "HEAD"))
                clone_repo(home / "plain", home / "copy")
                self.assertEqual("origin", git(home / "copy", "remote"))


if __name__ == "__main__":
    unittest.main()
