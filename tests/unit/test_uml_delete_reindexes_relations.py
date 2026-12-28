import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the UML editor needs tkinter")

from eostudio.gui.editors.uml_editor import UMLEditor  # noqa: E402


@pytest.fixture
def root():
    if sys.platform == "darwin" and os.environ.get("CI"):
        pytest.skip("no window server on macOS CI runners")
    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display available: {exc}")
    r.withdraw()
    yield r
    r.destroy()
    gc.collect()  # free the interpreter here: Tcl aborts if another thread's collection does it


@pytest.mark.parametrize(
    "deleted, expected",
    [("A", ["B --|> C", "C --|> D"]), ("B", ["C --|> D"]), ("C", []), ("D", ["B --|> C"])],
)
def test_relations_after_deleting_a_class(root, monkeypatch, deleted, expected):
    editor = UMLEditor(root)
    for name in "ABCD":
        editor._elements["Class"].append({**editor._mk("class", 0, 0), "name": name})
    for start, end in ((1, 2), (2, 3)):
        editor._relations["Class"].append({"type": "inheritance", "from": start, "to": end, "label": ""})

    editor._sel = "ABCD".index(deleted)
    editor._del("Class")

    exported = []
    monkeypatch.setattr(editor, "_code_win", lambda title, code: exported.append(code))
    editor._export("PlantUML")
    assert [line for line in exported[0].splitlines() if "|>" in line] == expected
