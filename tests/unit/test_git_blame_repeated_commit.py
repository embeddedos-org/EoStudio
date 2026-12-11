"""GitIntegration.blame() gives every line its author and date.

``git blame --porcelain`` prints a commit's author and author-time only
the first time that commit appears; later lines from the same commit get
just the header and the content. blame() used to return those later lines
without "author" or "date".
"""

import os
import shutil
import subprocess

import pytest

from eostudio.core.ide.git_integration import GitIntegration

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo, *args, name="Ann", email="ann@example.com", when="2024-01-02T03:04:05+00:00"):
    env_args = [
        "-c",
        f"user.name={name}",
        "-c",
        f"user.email={email}",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "core.autocrlf=false",
    ]
    subprocess.run(
        ["git", *env_args, *args],
        cwd=repo,
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when},
    )


def _write(path, lines):
    path.write_bytes(("\n".join(lines) + "\n").encode())


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _write(tmp_path / "notes.txt", ["one", "two", "three", "four"])
    _git(tmp_path, "add", "notes.txt")
    _git(tmp_path, "commit", "-q", "-m", "first")
    _write(tmp_path / "notes.txt", ["one", "TWO", "three", "four", "five"])
    _git(
        tmp_path,
        "commit",
        "-q",
        "-am",
        "second",
        name="Bob",
        email="bob@example.com",
        when="2024-02-03T04:05:06+00:00",
    )
    return tmp_path


ANN = ("Ann", "1704164645")
BOB = ("Bob", "1706933106")


def test_every_line_has_author_and_date(repo):
    entries = GitIntegration(str(repo)).blame("notes.txt")

    assert [e["content"] for e in entries] == ["one", "TWO", "three", "four", "five"]
    assert [e["line_no"] for e in entries] == ["1", "2", "3", "4", "5"]
    assert [(e.get("author"), e.get("date")) for e in entries] == [ANN, BOB, ANN, ANN, BOB]


def test_lines_of_one_commit_share_its_hash(repo):
    entries = GitIntegration(str(repo)).blame("notes.txt")
    by_author = {}
    for e in entries:
        by_author.setdefault(e["author"], set()).add(e["commit"])
    assert {k: len(v) for k, v in by_author.items()} == {"Ann": 1, "Bob": 1}


def test_single_commit_file(tmp_path):
    _git(tmp_path, "init", "-q")
    _write(tmp_path / "a.txt", ["x", "y", "z"])
    _git(tmp_path, "add", "a.txt")
    _git(tmp_path, "commit", "-q", "-m", "only")

    entries = GitIntegration(str(tmp_path)).blame("a.txt")

    assert [(e["content"], e.get("author"), e.get("date")) for e in entries] == [
        ("x", "Ann", "1704164645"),
        ("y", "Ann", "1704164645"),
        ("z", "Ann", "1704164645"),
    ]
