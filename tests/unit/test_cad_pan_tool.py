import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the CAD editor needs tkinter")

from eostudio.gui.editors.cad_editor import CADEditor  # noqa: E402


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
    editor._on_sketch_press(SimpleNamespace(x=start[0], y=start[1]))
    editor._on_sketch_drag(SimpleNamespace(x=end[0], y=end[1]))
    editor._on_sketch_release(SimpleNamespace(x=end[0], y=end[1]))


def test_the_pan_tool_moves_the_view_and_draws_nothing(root):
    editor = CADEditor(root)
    assert editor._sketch.bind("<B1-Motion>")
    editor._toolbar.select_tool("pan")
    _drag(editor, (100, 100), (160, 130))
    _drag(editor, (100, 100), (90, 100))
    assert editor._sketch.world_to_screen(0, 0) == (50, 30)
    assert editor._sketch_entities == []


def test_the_line_tool_still_draws(root):
    editor = CADEditor(root)
    _drag(editor, (100, 100), (160, 140))
    assert editor._sketch_entities == [{"type": "line", "p0": (100, 100), "p1": (160, 140)}]
    assert editor._sketch.world_to_screen(0, 0) == (0, 0)
