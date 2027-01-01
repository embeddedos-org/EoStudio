"""SmartDiff.render_unified() keeps the whitespace at the end of a line."""

import pytest

from eostudio.core.ide.smart_diff import SmartDiff


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("a  \nb\n", "a\nb\n", ["-a  ", "+a"]),
        ("a\nb\n", "a\t\nb\n", ["-a", "+a\t"]),
        ("a\r\nb\r\n", "c\r\nb\r\n", ["-a\r", "+c\r"]),
        ("a", "b", ["-a", "+b"]),
    ],
)
def test_changed_lines(old, new, expected):
    diff = SmartDiff()
    rendered = diff.render_unified(diff.compare_text(old, new))
    assert rendered.split("\n")[-2:] == expected
