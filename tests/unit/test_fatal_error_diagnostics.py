"""GCC and Clang write "fatal error:" when they cannot go on, as for a missing header."""

from __future__ import annotations

import pytest

from eostudio.core.devtools.build_system import BuildDiagnostic, BuildSystemManager


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (
            "src/main.c:3:10: fatal error: board.h: No such file or directory",
            "board.h: No such file or directory",
        ),
        ("src/main.c:3:10: fatal error: 'board.h' file not found", "'board.h' file not found"),
        ("src/main.c:3:10: error: expected ';'", "expected ';'"),
    ],
)
def test_error_line_gives_a_diagnostic(tmp_path, line, message):
    assert BuildSystemManager(str(tmp_path)).parse_errors(line + "\n") == [
        BuildDiagnostic(file="src/main.c", line=3, column=10, message=message, severity="error")
    ]
