"""Local-only Git fixtures shared by the documentation test suites."""

import os
from pathlib import Path
import subprocess
import unittest
from unittest import mock


def fixture_env():
    # git -C changes cwd but cannot override an inherited worktree, index or object DB.
    return {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ALLOW_PROTOCOL": "file"}


def isolate_git():
    """Keep Git calls made by the code under test in the same environment as the fixtures."""
    patch = mock.patch.dict(os.environ, fixture_env(), clear=True)
    patch.start()
    unittest.addModuleCleanup(patch.stop)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, *args],
                          env=fixture_env(), capture_output=True, text=True, check=True).stdout.strip()


def clone_repo(origin: Path, destination: Path) -> None:
    git(origin.parent, "clone", "-q", "--origin", "origin", str(origin), str(destination))
