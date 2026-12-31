"""Every line of a panel is equally wide on the screen."""

import re
import unicodedata

from eostudio.core.ui.dashboard import THEMES, Painter


def _columns(line):
    visible = re.sub(r"\033\[[0-9;]*m", "", line)
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in visible)


def _widths(title, lines):
    return {_columns(line) for line in Painter(THEMES["dark"]).box(title, lines, width=30).splitlines()}


def test_coloured_text_does_not_move_the_border():
    painter = Painter(THEMES["dark"])
    assert _widths("Git", ["plain", painter.accent("Branch:") + " " + painter.bold("main")]) == {32}


def test_an_emoji_in_the_title_counts_as_two_columns():
    assert _widths("\U0001f4c1 Project", ["plain"]) == {32}


def test_plain_text_is_unchanged():
    assert _widths("Title", ["", "one", "two words"]) == {32}
