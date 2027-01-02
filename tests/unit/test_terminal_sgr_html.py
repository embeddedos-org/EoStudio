"""AnsiParser.to_html() follows extended colours and attribute resets."""

import pytest

from eostudio.core.ide.terminal import AnsiParser


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("\x1b[31mred\x1b[0m plain", '<span class="ansi-red">red</span> plain'),
        ("\x1b[1;31mx", '<span class="ansi-bold"><span class="ansi-red">x</span></span>'),
        ("\x1b[38;5;1mred", '<span class="ansi-red">red</span>'),
        ("\x1b[38;5;9mred", '<span class="ansi-bright_red">red</span>'),
        ("\x1b[48;5;4mx", '<span class="ansi-bg_blue">x</span>'),
        ("\x1b[48;5;12mx", "x"),
        ("\x1b[38;5;208mx", "x"),
        ("\x1b[38;2;0;31;4mx", "x"),
        ("\x1b[38;5;208;1mx", '<span class="ansi-bold">x</span>'),
        ("\x1b[32;38;5;208mx", "x"),
        ("\x1b[1mb\x1b[22m n", '<span class="ansi-bold">b</span> n'),
        ("\x1b[31mr\x1b[39m n", '<span class="ansi-red">r</span> n'),
        ("\x1b[41mr\x1b[49m n", '<span class="ansi-bg_red">r</span> n'),
        ("\x1b[31mr\x1b[32mg", '<span class="ansi-red">r</span><span class="ansi-green">g</span>'),
        ("\x1b[38mx", "x"),
        ("a < b", "a &lt; b"),
    ],
)
def test_to_html(text, expected):
    assert AnsiParser.to_html(text) == expected
