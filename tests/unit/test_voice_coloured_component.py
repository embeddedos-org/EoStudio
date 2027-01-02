"""A colour in "add a blue button" is the component's colour, not its type."""

from __future__ import annotations

from eostudio.core.ai.voice_to_code import VoiceToCode


def _component(text):
    return VoiceToCode().process_text(text).parameters["action"]["component"]


def test_example_from_the_module_docstring():
    component = _component("Add a blue button labeled Submit")
    assert (component["type"], component["label"], component["fill"]) == ("Button", "Submit", "#3B82F6")


def test_colour_without_label():
    component = _component("add an Orange card")
    assert (component["type"], component["label"], component["fill"]) == ("Card", "Card", "#F97316")


def test_command_without_colour_is_unchanged():
    assert _component("add a button labeled Submit") == {
        "type": "Button",
        "label": "Submit",
        "position": {"x": 100, "y": 100},
        "size": {"width": 120, "height": 40},
    }


def test_other_design_commands_keep_their_target():
    action = VoiceToCode().process_text("change color to red").parameters["action"]
    assert action == {"action": "set_property", "property": "fill", "value": "#EF4444"}
    assert VoiceToCode().process_text("delete selected").parameters == {"action": {"action": "delete_selected"}}
