"""AnsiParser removes private-mode and two-character escape sequences."""

import pytest

from eostudio.core.ide.terminal import AnsiParser


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("\x1b[?2004h$ ls\x1b[?2004l", "$ ls"),
        ("\x1b[?25lworking\x1b[?25h", "working"),
        ("\x1b[>4;1mtext\x1b[1 q", "text"),
        ("\x1b=\x1b7text\x1b8\x1b>", "text"),
        ("\x1b[1;31mred\x1b[0m \x1b]0;title\x07plain", "red plain"),
        ("a[0] = [1;2]", "a[0] = [1;2]"),
    ],
)
def test_strip(text, expected):
    assert AnsiParser.strip(text) == expected


def test_to_html_drops_private_sequences():
    assert AnsiParser.to_html("\x1b[?2004h\x1b[31mred\x1b[0m") == '<span class="ansi-red">red</span>'


def test_parse_reports_the_same_segments():
    assert AnsiParser.parse("\x1b[?25la\x1b[31mb") == [("a", "m", [31]), ("b", "", [])]
