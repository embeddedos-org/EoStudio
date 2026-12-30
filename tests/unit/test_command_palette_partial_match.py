"""CommandPalette.search() returns only commands that contain every query character."""

from eostudio.core.ui.dashboard import CommandPalette


def _titles(query):
    return [command.title for command in CommandPalette().search(query, limit=100)]


def test_a_partial_match_is_not_a_result():
    assert _titles("sqz") == []


def test_only_the_matching_command_is_listed():
    assert _titles("format") == ["Format Code"]


def test_letters_in_order_still_match():
    assert "Save File" in _titles("svfl")
