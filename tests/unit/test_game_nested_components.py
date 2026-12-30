"""Nested components reach the Unity and Unreal exports."""

import re

from eostudio.codegen.game_engine import GameEngineExporter

ROW = {
    "type": "Container",
    "label": "Buttons",
    "direction": "row",
    "children": [{"type": "Button", "label": "Play"}, {"type": "Button", "label": "Quit"}],
}
MENU = {"type": "Card", "label": "Menu", "children": [{"type": "Text", "label": "Title"}, ROW]}


def _generate(target, path, components):
    return GameEngineExporter(target).generate([{"name": "Main", "components": components}])[path]


def test_unity_objects_have_their_parents():
    source = _generate("unity", "Assets/Scripts/MainController.cs", [{"type": "Text", "label": "Score"}, MENU])
    names = dict(re.findall(r'var (\w+) = new GameObject\("(\w+)"\);', source))
    parents = re.findall(r"(\w+)\.transform\.SetParent\((\w+)\.transform, false\);", source)
    assert sorted(names.values()) == ["Buttons", "Menu", "Play", "Quit", "Score", "Title"]
    assert {names[child]: names[parent] for child, parent in parents} == {
        "Title": "Menu",
        "Buttons": "Menu",
        "Play": "Buttons",
        "Quit": "Buttons",
    }
    assert source.count("AddComponent<VerticalLayoutGroup>") == 1
    assert source.count("AddComponent<HorizontalLayoutGroup>") == 1


def test_unreal_declares_nested_properties():
    source = _generate("unreal", "Source/MainActor.h", [MENU])
    assert re.findall(r"(?:FString|bool) (\w+) = ", source) == ["Title", "bPlayPressed", "bQuitPressed"]


def test_unreal_property_names_are_unique():
    name = {"type": "Text", "label": "Name"}
    source = _generate("unreal", "Source/MainActor.h", [name, {"type": "Card", "label": "Name", "children": [name]}])
    assert re.findall(r"FString (\w+) = ", source) == ["Name", "Name2"]


def test_empty_containers_are_still_skipped():
    source = _generate("unity", "Assets/Scripts/MainController.cs", [{"type": "Container", "label": "Empty"}])
    assert "GameObject" not in source
