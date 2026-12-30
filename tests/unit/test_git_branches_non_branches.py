"""GitIntegration.branches() returns the names of branches only."""

import shutil
import subprocess

import pytest

from eostudio.core.ide.git_integration import GitIntegration

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(cwd, *args):
    config = ["-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *config, *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture()
def repo(tmp_path):
    _git(tmp_path, "init", "app")
    repo = tmp_path / "app"
    _git(repo, "checkout", "-b", "main")
    _git(repo, "commit", "--allow-empty", "-m", "first")
    _git(repo, "branch", "feature/login")
    return repo


def test_branch_of_another_worktree(repo):
    _git(repo, "worktree", "add", "../other", "feature/login")
    assert GitIntegration(str(repo)).branches() == ["feature/login", "main"]


def test_detached_head_and_remote_alias(repo, tmp_path):
    _git(tmp_path, "clone", "app", "copy")
    copy = GitIntegration(str(tmp_path / "copy"))
    _git(tmp_path / "copy", "checkout", "--detach")
    assert copy.branches() == ["main"]
    assert copy.branches(all=True) == ["main", "remotes/origin/feature/login", "remotes/origin/main"]


def test_repository_without_commits(tmp_path):
    _git(tmp_path, "init")
    assert GitIntegration(str(tmp_path)).branches() == []
