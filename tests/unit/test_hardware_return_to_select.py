import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the hardware editor needs tkinter")

from eostudio.gui.editors.hardware_editor import _CL, HardwareEditor  # noqa: E402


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


def _drag(editor, start, end):
    editor._sclk(SimpleNamespace(x=start[0], y=start[1]))
    editor._smov(SimpleNamespace(x=end[0], y=end[1]))
    editor._srel(SimpleNamespace(x=end[0], y=end[1]))


def test_a_placed_component_can_be_selected_and_moved(root):
    editor = HardwareEditor(root)
    editor._sset(_CL[0])
    _drag(editor, (100, 100), (100, 100))
    _drag(editor, (100, 100), (160, 140))
    assert [(c["ref"], c["x"], c["y"]) for c in editor._comps] == [("R1", 160, 140)]


def test_drawing_a_wire_returns_to_selecting(root):
    editor = HardwareEditor(root)
    editor._sset(_CL[0])
    _drag(editor, (100, 100), (100, 100))
    editor._tool = "__wire__"  # what the Wire Mode button does
    _drag(editor, (125, 100), (200, 100))
    _drag(editor, (100, 100), (100, 150))
    assert editor._wires == [(125, 100, 200, 100)]
    assert (editor._comps[0]["x"], editor._comps[0]["y"]) == (100, 150)
