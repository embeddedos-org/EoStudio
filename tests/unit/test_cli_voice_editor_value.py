"""``EoStudio voice`` prints which editor command it recognised."""

from __future__ import annotations

import re

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli


def _voice(*args: str) -> str:
    result = CliRunner().invoke(cli, ["voice", *args])
    assert result.exit_code == 0, result.output
    return result.output


def _value_lines(output: str) -> list:
    return [line for line in output.splitlines() if line.startswith("Value:")]


@pytest.mark.parametrize(
    ("one", "other"),
    [("undo", "redo"), ("zoom in", "zoom out"), ("zoom in", "reset zoom"), ("split right", "split down")],
)
def test_commands_that_share_an_intent_can_be_told_apart(one, other):
    first, second = _voice(one), _voice(other)

    assert first != second
    assert _value_lines(first) == [f"Value: {one}"]
    assert _value_lines(second) == [f"Value: {other}"]


@pytest.mark.parametrize("number", ["1", "42", "1000"])
def test_go_to_line_prints_the_line(number):
    output = _voice(f"go to line {number}")

    assert "Intent: goto_line" in output
    assert _value_lines(output) == [f"Value: {number}"]


@pytest.mark.parametrize(
    ("text", "value"),
    [("Undo", "undo"), ("REDO", "redo"), ("Zoom Out", "zoom out"), ("please go to line 7 now", "7")],
)
def test_the_value_does_not_depend_on_how_the_command_was_typed(text, value):
    assert _value_lines(_voice(text)) == [f"Value: {value}"]


@pytest.mark.parametrize(
    "text",
    ["save", "open file", "close tab", "run", "format code", "find in files", "toggle terminal", "hide sidebar"],
)
def test_every_editor_command_prints_a_value(text):
    output = _voice(text)

    assert "Command type: EDITOR_ACTION" in output
    assert len(_value_lines(output)) == 1
    assert re.fullmatch(r"Value: \S.*", _value_lines(output)[0])


def test_the_value_follows_the_three_lines_printed_before():
    assert _voice("redo") == "\nCommand type: EDITOR_ACTION\nIntent: undo_redo\nConfidence: 90%\nValue: redo\n"


def test_dictation_output_is_unchanged():
    assert _voice("define a function called calculate total") == (
        "\nCommand type: CODE_DICTATION\nIntent: define_function\nConfidence: 85%\n"
        "\nGenerated code:\ndef calculate_total():\n    pass\n\n"
    )


@pytest.mark.parametrize(
    "text",
    ["if status equals 200", "assign total to 5", "add a button labeled Submit", "what is the weather"],
)
def test_other_kinds_of_command_print_no_value_line(text):
    output = _voice(text)

    assert "Command type: EDITOR_ACTION" not in output
    assert _value_lines(output) == []
