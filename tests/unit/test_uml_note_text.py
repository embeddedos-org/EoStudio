import gc
import os
import sys
from types import SimpleNamespace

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


def test_the_text_of_a_note_can_be_edited(root):
    editor = UMLEditor(root)
    opened = []
    editor._cls_edit = lambda tab, index: opened.append(index)
    editor._tool = "note"
    editor._click(SimpleNamespace(x=10, y=10), "Class")
    editor._tool = "enum"
    editor._click(SimpleNamespace(x=300, y=10), "Class")
    editor._click(SimpleNamespace(x=20, y=20), "Class")

    labels = [row.winfo_children()[0].cget("text") for row in editor._pw if row.winfo_class() == "Frame"]
    assert "Text" in labels
    editor._pchg("text", "Created by the importer", "Class")
    canvas = editor._cvs["Class"]
    assert "Created by the importer" in [canvas.itemcget(i, "text") for i in canvas.find_all() if canvas.type(i) == "text"]

    editor._dbl(SimpleNamespace(x=20, y=20), "Class")
    editor._dbl(SimpleNamespace(x=310, y=20), "Class")
    assert opened == [1]
