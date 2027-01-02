from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter", reason="the UML editor needs tkinter")

from eostudio.gui.editors.uml_editor import UMLEditor  # noqa: E402


@pytest.mark.parametrize(
    "kind, annotation",
    [("class", []), ("interface", ["<<interface>>"]), ("abstract", ["<<abstract>>"]), ("enum", ["<<enumeration>>"])],
)
def test_mermaid_export_keeps_the_kind(kind, annotation):
    # _export() reads the diagram and hands the text to _code_win(), so no window is needed.
    shown = []
    element = {"type": kind, "name": "Shape", "attributes": ["+id: int"], "methods": []}
    editor = SimpleNamespace(
        _tab="Class",
        _elements={"Class": [element]},
        _relations={"Class": []},
        _code_win=lambda title, code: shown.append(code),
    )
    UMLEditor._export(editor, "Mermaid")
    lines = [line.strip() for line in shown[0].split("\n")]
    assert lines == ["classDiagram", "class Shape {", *annotation, "+id: int", "}"]
