"""GitIntegration returns paths without git's quoting and escaping."""

import shutil
import subprocess
import sys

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


def test_status_path_can_be_staged(git, tmp_path):
    (tmp_path / "my file.txt").write_text("x", encoding="utf-8")
    entries = git.status()
    assert entries == [{"status": "??", "file": "my file.txt"}]
    git.add([entries[0]["file"]])
    assert git.status() == [{"status": "A ", "file": "my file.txt"}]


def test_status_reports_a_rename_and_the_entry_after_it(git, tmp_path):
    (tmp_path / "old name.txt").write_text("some text\n", encoding="utf-8")
    git.add()
    git.commit("first")
    (tmp_path / "old name.txt").rename(tmp_path / "new name.txt")
    git.add()
    (tmp_path / "z.txt").write_text("x", encoding="utf-8")
    assert git.status() == [
        {"status": "R ", "file": "old name.txt -> new name.txt"},
        {"status": "??", "file": "z.txt"},
    ]


@pytest.mark.skipif(sys.platform == "win32", reason="git output is decoded with the ANSI code page")
def test_conflict_in_a_non_ascii_file_name(git, tmp_path):
    path = tmp_path / "caf\u00e9.txt"
    path.write_text("base\n", encoding="utf-8")
    git.add()
    git.commit("base")
    main = git.branch()
    git.checkout("side", create=True)
    path.write_text("side\n", encoding="utf-8")
    git.add()
    git.commit("side")
    git.checkout(main)
    path.write_text("main\n", encoding="utf-8")
    git.add()
    git.commit("main")
    subprocess.run(["git", "merge", "side"], cwd=tmp_path, capture_output=True)
    assert len(git.get_conflicts()) == 1
    assert (tmp_path / git.get_conflicts()[0]).exists()
