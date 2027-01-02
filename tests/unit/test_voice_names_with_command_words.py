"""Names that contain a word such as "save" do not trigger that editor command."""

from __future__ import annotations

import pytest

from eostudio.core.ai.voice_to_code import VoiceCommandType, VoiceToCode


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("define a function called save user", "def save_user():\n    pass\n"),
        ("Define a function named find", "def find():\n    pass\n"),
        ("create a class called file format", "class FileFormat:\n    def __init__(self):\n        pass\n"),
    ],
)
def test_dictated_names(text, code):
    command = VoiceToCode().process_text(text)
    assert command.command_type is VoiceCommandType.CODE_DICTATION
    assert command.generated_code == code


@pytest.mark.parametrize("label", ["Save", "Undo", "Search", "Close"])
def test_button_labels(label):
    command = VoiceToCode().process_text(f"add a button labeled {label}")
    component = command.parameters["action"]["component"]
    assert (component["type"], component["label"]) == ("Button", label)


@pytest.mark.parametrize(
    ("text", "intent"),
    [("save the file", "save"), ("undo", "undo_redo"), ("create new file", "open"), ("find in files", "find")],
)
def test_editor_commands_still_work(text, intent):
    command = VoiceToCode().process_text(text)
    assert (command.command_type, command.intent) == (VoiceCommandType.EDITOR_ACTION, intent)
