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


def _arrows(canvas):
    return [i for i in canvas.find_all() if canvas.type(i) == "line" and canvas.itemcget(i, "arrow") == "last"]


@pytest.mark.parametrize("tab, element, relation", [("Sequence", "lifeline", "self_msg"), ("Class", "class", "association")])
def test_a_relation_to_the_same_element_is_drawn_outside_it(root, tab, element, relation):
    editor = UMLEditor(root)
    editor._tool = element
    editor._click(SimpleNamespace(x=100, y=100), tab)
    editor._tool = relation
    for _ in range(2):
        editor._click(SimpleNamespace(x=110, y=110), tab)
    canvas = editor._cvs[tab]
    (arrow,) = _arrows(canvas)
    placed = editor._elements[tab][0]
    right = placed["x"] + placed["w"]
    xs = canvas.coords(arrow)[::2]
    assert xs[0] == xs[-1] == right
    assert max(xs) >= right + 20


def test_a_relation_between_two_elements_joins_their_centres(root):
    editor = UMLEditor(root)
    for x in (0, 200):
        editor._tool = "lifeline"
        editor._click(SimpleNamespace(x=x, y=0), "Sequence")
    editor._tool = "sync_msg"
    editor._click(SimpleNamespace(x=5, y=5), "Sequence")
    editor._click(SimpleNamespace(x=205, y=5), "Sequence")
    canvas = editor._cvs["Sequence"]
    assert canvas.coords(_arrows(canvas)[0]) == [40.0, 15.0, 240.0, 15.0]
