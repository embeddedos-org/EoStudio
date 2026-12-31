"""``EoStudio complete FILE --line N`` checks that line N is in the file."""

from __future__ import annotations

from pathlib import Path
from typing import List

import pytest
from click.testing import CliRunner, Result

from eostudio.cli.main import cli
from eostudio.core.ai.inline_completion import CompletionContext, InlineCompletionEngine

CODE = "import os\n\ndef name():\n    return os.name"


@pytest.fixture
def contexts(monkeypatch: pytest.MonkeyPatch) -> List[CompletionContext]:
    """Record what the command asks the engine for, and ask no model."""
    seen: List[CompletionContext] = []
    monkeypatch.setattr(InlineCompletionEngine, "complete", lambda self, ctx, multiline=False: seen.append(ctx))
    return seen


def complete(tmp_path: Path, code: str, *args: str) -> Result:
    path = tmp_path / "app.py"
    path.write_text(code, encoding="utf-8")
    return CliRunner().invoke(cli, ["complete", str(path), *args])


@pytest.mark.parametrize(
    ("code", "line", "last"),
    [(CODE, 5, 4), (CODE, 99, 4), (CODE + "\n", 6, 5), ("", 2, 1)],
    ids=["next-line", "far", "after-final-newline", "empty-file"],
)
def test_line_past_the_end_is_a_usage_error(
    tmp_path: Path, contexts: List[CompletionContext], code: str, line: int, last: int
) -> None:
    result = complete(tmp_path, code, "--line", str(line))
    assert result.exit_code == 2, repr(result.exception)
    assert f"{line} is past the end of" in result.output
    assert f"ends at line {last}." in result.output
    assert contexts == []


@pytest.mark.parametrize("line", ["0", "-1", "-99"])
def test_line_below_one_is_a_usage_error(tmp_path: Path, contexts: List[CompletionContext], line: str) -> None:
    result = complete(tmp_path, CODE, "--line", line)
    assert result.exit_code == 2, repr(result.exception)
    assert "--line" in result.output
    assert contexts == []


@pytest.mark.parametrize(
    ("code", "line", "prefix"),
    [
        (CODE, 1, "import os"),
        (CODE, 2, "import os\n"),
        (CODE, 4, CODE),
        (CODE + "\n", 5, CODE + "\n"),  # the empty line after the last newline
        ("", 1, ""),
    ],
    ids=["first", "blank", "last", "after-final-newline", "empty-file"],
)
def test_line_in_the_file_completes_at_its_end(
    tmp_path: Path, contexts: List[CompletionContext], code: str, line: int, prefix: str
) -> None:
    result = complete(tmp_path, code, "--line", str(line))
    assert result.exit_code == 0, result.output
    assert [(ctx.prefix, ctx.suffix) for ctx in contexts] == [(prefix, code[len(prefix) :])]


def test_without_line_completes_at_the_end_of_the_file(tmp_path: Path, contexts: List[CompletionContext]) -> None:
    result = complete(tmp_path, CODE)
    assert result.exit_code == 0, result.output
    assert [(ctx.prefix, ctx.suffix) for ctx in contexts] == [(CODE, "")]
