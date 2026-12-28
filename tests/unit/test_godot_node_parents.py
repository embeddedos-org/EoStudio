"""Nodes in an exported Godot scene sit under the node that holds them in the design."""

from __future__ import annotations

import re

from eostudio.codegen.game_engine import GameEngineExporter

NODE = re.compile(r'^\[node name="([^"]*)" type="([^"]*)"(?: parent="([^"]*)")?\]$', re.M)


def export(*components):
    screens = [{"name": "Main", "components": list(components)}]
    return GameEngineExporter("godot").generate(screens)["scenes/Main.tscn"]


def tree(scene):
    """Map each node's path from the scene root to its type.

    Godot reads a scene from top to bottom, so a parent has to be there before its children.
    """
    nodes = {}
    for name, kind, parent in NODE.findall(scene):
        if not parent:
            continue  # the scene root
        assert parent == "." or parent in nodes, f"{name}: parent {parent!r} is not in the scene"
        path = name if parent == "." else f"{parent}/{name}"
        assert path not in nodes, f"two nodes at {path!r}"
        nodes[path] = kind
    return nodes


def text(label):
    return {"type": "Text", "label": label}


def test_components_on_the_screen_are_children_of_the_root():
    scene = export(text("Title"), {"type": "Button", "label": "Play"})
    assert tree(scene) == {"Title": "Label", "Play": "Button"}


def test_children_of_a_container_are_inside_it():
    scene = export(
        {"type": "Container", "label": "Menu", "children": [text("Title"), {"type": "Button", "label": "Play"}]},
        text("Footer"),
    )
    assert tree(scene) == {"Menu": "VBoxContainer", "Menu/Title": "Label", "Menu/Play": "Button", "Footer": "Label"}


def test_nested_containers_use_the_full_path():
    inner = {"type": "Container", "label": "Row", "children": [text("Score")]}
    scene = export({"type": "Container", "label": "Menu", "children": [inner]})
    assert tree(scene) == {"Menu": "VBoxContainer", "Menu/Row": "VBoxContainer", "Menu/Row/Score": "Label"}


def test_children_of_a_card_are_exported_one_below_the_other():
    scene = export({"type": "Card", "label": "Player", "children": [text("Name"), text("Level")]})
    assert tree(scene) == {
        "Player": "PanelContainer",
        "Player/Content": "VBoxContainer",
        "Player/Content/Name": "Label",
        "Player/Content/Level": "Label",
    }


def test_two_containers_with_one_label_keep_their_own_children():
    scene = export(
        {"type": "Container", "label": "Row", "children": [text("Lives")]},
        {"type": "Container", "label": "Row", "children": [text("Score")]},
    )
    assert tree(scene) == {
        "Row": "VBoxContainer",
        "Row/Lives": "Label",
        "Row_2": "VBoxContainer",
        "Row_2/Score": "Label",
    }


def test_punctuation_in_a_label_does_not_break_the_parent_path():
    scene = export({"type": "Container", "label": "HP/MP: v1.0", "children": [text('Say "hi"')]})
    assert tree(scene) == {"HpmpV10": "VBoxContainer", "HpmpV10/Sayhi": "Label"}
    assert 'text = "Say \\"hi\\""' in scene


def test_backslash_in_a_label_does_not_break_the_node_name():
    scene = export(
        {"type": "Container", "label": "C:\\Users", "children": [text("Back\\")]},
        {"type": "Container", "label": "CUsers", "children": [text("Next")]},
    )
    assert tree(scene) == {
        "Cusers": "VBoxContainer",
        "Cusers/Back": "Label",
        "Cusers_2": "VBoxContainer",
        "Cusers_2/Next": "Label",
    }
    assert 'text = "Back\\\\"' in scene
