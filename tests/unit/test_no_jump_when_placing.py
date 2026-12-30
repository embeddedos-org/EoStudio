import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the editors needs tkinter")

from eostudio.gui.editors.simulation_editor import SimulationEditor  # noqa: E402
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


def test_a_placed_simulation_block_follows_the_mouse(root):
    editor = SimulationEditor(root)
    editor._set_tool("sine")
    editor._click(SimpleNamespace(x=0, y=0))
    editor._click(SimpleNamespace(x=70, y=30))
    editor._set_tool("gain")
    editor._click(SimpleNamespace(x=300, y=200))
    editor._drag(SimpleNamespace(x=310, y=205))
    assert (editor._blocks[1]["x"], editor._blocks[1]["y"]) == (310, 205)


def test_a_placed_uml_element_follows_the_mouse(root):
    editor = UMLEditor(root)
    editor._tool = "class"
    editor._click(SimpleNamespace(x=0, y=0), "Class")
    editor._click(SimpleNamespace(x=150, y=80), "Class")
    editor._tool = "class"
    editor._click(SimpleNamespace(x=300, y=200), "Class")
    editor._drag(SimpleNamespace(x=310, y=205), "Class")
    placed = editor._elements["Class"][1]
    assert (placed["x"], placed["y"]) == (310, 205)
