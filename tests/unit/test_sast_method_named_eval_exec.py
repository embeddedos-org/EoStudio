"""SAST-003 must report eval() and exec(), not unrelated methods with those names."""

from __future__ import annotations

import pytest

from eostudio.core.security.hardening import SecurityScanner


def _reported(tmp_path, line: str) -> bool:
    path = tmp_path / "sample.js"
    path.write_text(line + "\n", encoding="utf-8")
    return "SAST-003" in [v.id for v in SecurityScanner().scan_file(str(path))]


@pytest.mark.parametrize(
    "line",
    [
        "eval(user_input)",
        "result = eval (user_input)",
        "if x: exec(code)",
        "builtins.eval(text)",
        "window.eval(text);",
        "child_process.exec(cmd);",
        "Runtime.getRuntime().exec(cmd);",
    ],
)
def test_code_execution_is_reported(tmp_path, line):
    assert _reported(tmp_path, line)


@pytest.mark.parametrize("line", ["const m = /a+/.exec(text);", "m = pattern.exec(text)", "model.eval()", "retrieval(x)"])
def test_other_methods_are_not_reported(tmp_path, line):
    assert not _reported(tmp_path, line)
