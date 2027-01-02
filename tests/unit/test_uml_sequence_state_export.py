from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter", reason="the UML editor needs tkinter")

from eostudio.gui.editors.uml_editor import UMLEditor  # noqa: E402


def _export(tab, elements, relations, fmt):
    # _export() reads the diagram and hands the text to _code_win(), so no window is needed.
    shown = []
    editor = SimpleNamespace(
        _tab=tab,
        _elements={tab: elements},
        _relations={tab: relations},
        _code_win=lambda title, code: shown.append(code),
    )
    UMLEditor._export(editor, fmt)
    return shown[0].split("\n")


def _relation(kind, start, end, label=""):
    return {"type": kind, "from": start, "to": end, "label": label}


SEQUENCE = (
    [
        {"type": "lifeline", "name": "Object", "x": 300},
        {"type": "actor", "name": "User", "x": 0},
        {"type": "lifeline", "name": "Object", "x": 600},
    ],
    [
        _relation("sync_msg", 1, 0, "Sync Msg"),
        _relation("async_msg", 0, 2, "Async Msg"),
        _relation("self_msg", 2, 2, "Self Msg"),
        _relation("return_msg", 0, 1, "Return Msg"),
    ],
)
STATES = (
    [
        {"type": "initial", "name": "Initial"},
        {"type": "state", "name": "Idle"},
        {"type": "choice", "name": "Choice"},
        {"type": "state", "name": "Unused"},
        {"type": "final", "name": "Final"},
    ],
    [_relation("transition", 0, 1), _relation("transition", 1, 2), _relation("transition", 2, 4)],
)


def test_sequence_as_mermaid():
    assert _export("Sequence", *SEQUENCE, "Mermaid") == [
        "sequenceDiagram",
        "  actor p1 as User",
        "  participant p0 as Object",
        "  participant p2 as Object",
        "  p1->>p0: Sync Msg",
        "  p0-)p2: Async Msg",
        "  p2->>p2: Self Msg",
        "  p0-->>p1: Return Msg",
    ]


def test_sequence_as_plantuml():
    assert _export("Sequence", *SEQUENCE, "PlantUML") == [
        "@startuml",
        'actor "User" as p1',
        'participant "Object" as p0',
        'participant "Object" as p2',
        "p1 -> p0: Sync Msg",
        "p0 ->> p2: Async Msg",
        "p2 -> p2: Self Msg",
        "p0 --> p1: Return Msg",
        "@enduml",
    ]


def test_states():
    body = [
        'state "Idle" as s1',
        "state s2 <<choice>>",
        'state "Unused" as s3',
        "[*] --> s1",
        "s1 --> s2",
        "s2 --> [*]",
    ]
    assert _export("State Machine", *STATES, "PlantUML") == ["@startuml", *body, "@enduml"]
    assert _export("State Machine", *STATES, "Mermaid") == ["stateDiagram-v2", *(f"  {line}" for line in body)]


def test_class_diagrams_are_exported_as_before():
    animal = {"type": "class", "name": "Animal", "attributes": ["+name: String"], "methods": []}
    dog = {"type": "class", "name": "Dog", "attributes": [], "methods": []}
    lines = _export("Class", [animal, dog], [_relation("inheritance", 1, 0)], "Mermaid")
    assert lines == ["classDiagram", "  class Animal {", "    +name: String", "  }", "  class Dog {", "  }", "  Dog --|> Animal"]
