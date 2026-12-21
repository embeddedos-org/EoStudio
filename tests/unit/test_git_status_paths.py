"""GitSupercharger.status() must return file names, not porcelain v2 records."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from eostudio.core.devtools.devex import GitSupercharger


def _git(repo: Path, *args: str, check: bool = True) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        check=check,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    (tmp_path / "a file.txt").write_text("one\n")
    (tmp_path / "old.txt").write_text("a\nb\nc\nd\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "init")
    return tmp_path


def test_clean_tree(repo: Path) -> None:
    status = GitSupercharger(str(repo)).status()
    assert status["clean"] is True


def test_modified_and_untracked_files(repo: Path) -> None:
    (repo / "a file.txt").write_text("two two\n")
    (repo / "extra.txt").write_text("")
    status = GitSupercharger(str(repo)).status()
    assert status["unstaged"] == ["a file.txt"]
    assert status["untracked"] == ["extra.txt"]
    assert status["staged"] == []


def test_rename_reports_the_new_name(repo: Path) -> None:
    _git(repo, "mv", "old.txt", "new name.txt")
    (repo / "a file.txt").write_text("staged\n")
    _git(repo, "add", "a file.txt")
    status = GitSupercharger(str(repo)).status()
    assert sorted(status["staged"]) == ["a file.txt", "new name.txt"]
    assert status["unstaged"] == []


def test_merge_conflict_is_not_clean(repo: Path) -> None:
    _git(repo, "checkout", "-q", "-b", "other")
    (repo / "a file.txt").write_text("other\n")
    _git(repo, "commit", "-qam", "other")
    _git(repo, "checkout", "-q", "-")
    (repo / "a file.txt").write_text("ours\n")
    _git(repo, "commit", "-qam", "ours")
    _git(repo, "merge", "other", check=False)
    status = GitSupercharger(str(repo)).status()
    assert status["unstaged"] == ["a file.txt"]
    assert status["clean"] is False
