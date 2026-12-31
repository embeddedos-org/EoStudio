"""GitSupercharger.branches() must return real names and tracking counts."""

from __future__ import annotations

import subprocess

import pytest

from eostudio.core.devtools.devex import GitSupercharger


def _git(cwd, *args: str) -> str:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    done = subprocess.run(["git", *identity, *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main", "origin")
    origin = tmp_path / "origin"
    _git(origin, "commit", "-q", "--allow-empty", "-m", "Look ahead 3 frames, behind 2")
    _git(tmp_path, "clone", "-q", "origin", "repo")
    return tmp_path / "repo"


def test_names_and_counts(repo):
    _git(repo, "worktree", "add", "-q", "--no-track", "-b", "feature/login", "../wt")
    first = _git(repo, "rev-parse", "--short", "HEAD")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "Second")

    branches = {b.name: b for b in GitSupercharger(str(repo)).branches()}

    assert set(branches) == {"feature/login", "main", "remotes/origin/HEAD", "remotes/origin/main"}
    assert [name for name, b in branches.items() if b.is_current] == ["main"]
    assert {name for name, b in branches.items() if b.is_remote} == {"remotes/origin/HEAD", "remotes/origin/main"}
    assert (branches["main"].ahead, branches["main"].behind) == (1, 0)
    assert (branches["feature/login"].ahead, branches["feature/login"].behind) == (0, 0)
    assert branches["feature/login"].last_commit == first
    assert branches["remotes/origin/HEAD"].last_commit == first


def test_detached_head_is_not_a_branch(repo):
    _git(repo, "checkout", "-q", "--detach")
    branches = GitSupercharger(str(repo)).branches()
    assert "main" in [b.name for b in branches]
    assert not any(b.is_current or "(" in b.name for b in branches)
