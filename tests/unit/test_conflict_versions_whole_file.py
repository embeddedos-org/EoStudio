"""get_conflicts() must return the whole file for each side of a merge conflict."""

from __future__ import annotations

import subprocess

import pytest

from eostudio.core.devtools.devex import GitConflict, GitSupercharger


def _conflict(tmp_path, monkeypatch, content: str) -> GitConflict:
    (tmp_path / "app.cfg").write_text(content, encoding="utf-8")
    git = GitSupercharger(str(tmp_path))
    listed = subprocess.CompletedProcess([], 0, stdout="app.cfg\n", stderr="")
    monkeypatch.setattr(git, "_run", lambda *args: listed)
    [conflict] = git.get_conflicts()
    assert git.ai_resolve_conflict(conflict) == conflict.ours
    return conflict


def test_every_conflict_and_the_text_around_them(tmp_path, monkeypatch):
    conflict = _conflict(
        tmp_path,
        monkeypatch,
        "first\n"
        "<<<<<<< HEAD\na=1\n=======\na=2\n>>>>>>> other\n"
        "middle\n"
        "<<<<<<< HEAD\nb=1\n=======\nb=2\n>>>>>>> other\n"
        "last\n",
    )
    assert conflict.conflict_count == 2
    assert conflict.ours == "first\na=1\nmiddle\nb=1\nlast\n"
    assert conflict.theirs == "first\na=2\nmiddle\nb=2\nlast\n"


@pytest.mark.parametrize(
    ("block", "ours", "theirs"),
    [
        ("<<<<<<< HEAD\n=======\na=2\n>>>>>>> other\n", "", "a=2\n"),
        ("<<<<<<< HEAD\na=1\n=======\n>>>>>>> other\n", "a=1\n", ""),
        ("<<<<<<< Updated upstream\na=1\n=======\na=2\n>>>>>>> Stashed changes\n", "a=1\n", "a=2\n"),
        ("<<<<<<< HEAD\na=1\n||||||| 1a2b3c4\na=0\n=======\na=2\n>>>>>>> other", "a=1\n", "a=2\n"),
    ],
)
def test_forms_of_a_conflict(tmp_path, monkeypatch, block, ours, theirs):
    conflict = _conflict(tmp_path, monkeypatch, "x\n" + block)
    assert (conflict.ours, conflict.theirs) == ("x\n" + ours, "x\n" + theirs)
