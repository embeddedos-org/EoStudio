"""CommandHistory saves the commands of all sessions."""

import pytest

from eostudio.core.ide import terminal
from eostudio.core.ide.terminal import CommandHistory


@pytest.fixture(autouse=True)
def history_file(tmp_path, monkeypatch):
    monkeypatch.setattr(terminal, "_HISTORY_DIR", tmp_path)
    monkeypatch.setattr(terminal, "_HISTORY_FILE", tmp_path / "terminal_history.json")


def test_two_sessions_share_the_file():
    first, second = CommandHistory(), CommandHistory()
    first.add("a")
    second.add("b")
    second.add("c")
    first.add("d")
    assert CommandHistory().get_all() == ["a", "b", "c", "d"]
    assert first.get_all() == ["a", "d"]
    assert second.get_all() == ["b", "c"]


def test_limit_and_duplicates():
    history = CommandHistory(max_entries=3)
    for command in ("a", "b", "b", "c", "d"):
        history.add(command)
    assert history.get_all() == CommandHistory().get_all() == ["b", "c", "d"]


def test_clear_empties_the_file():
    first, second = CommandHistory(), CommandHistory()
    first.add("a")
    second.clear()
    first.add("b")
    assert CommandHistory().get_all() == ["b"]
