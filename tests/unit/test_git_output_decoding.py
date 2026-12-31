"""GitIntegration handles files that are not UTF-8."""

import shutil
import subprocess

import pytest

from eostudio.core.ide.git_integration import GitIntegration

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


@pytest.fixture()
def git(tmp_path):
    repo = GitIntegration(str(tmp_path))
    repo.init()
    for key, value in (("user.name", "Ann"), ("user.email", "ann@example.com"), ("commit.gpgsign", "false")):
        subprocess.run(["git", "config", key, value], cwd=tmp_path, check=True)
    return repo


def test_diff_of_a_latin1_file(git, tmp_path):
    path = tmp_path / "notes.txt"
    path.write_bytes(b"plain\n")
    git.add()
    path.write_bytes("caf\u00e9\n".encode("latin-1"))
    assert "+caf\ufffd" in git.diff().splitlines()


def test_blame_of_a_latin1_file(git, tmp_path):
    (tmp_path / "notes.txt").write_bytes("caf\u00e9\nend\n".encode("latin-1"))
    git.add()
    git.commit("first")
    assert [line["content"] for line in git.blame("notes.txt")] == ["caf\ufffd", "end"]


def test_utf8_text_is_unchanged(git, tmp_path):
    path = tmp_path / "notes.txt"
    path.write_bytes(b"plain\n")
    git.add()
    path.write_bytes("caf\u00e9 \u65e5\u672c\n".encode("utf-8"))
    assert "+caf\u00e9 \u65e5\u672c" in git.diff().splitlines()
