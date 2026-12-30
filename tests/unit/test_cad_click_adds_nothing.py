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


@pytest.mark.parametrize("tool", ["line", "rect", "circle", "arc", "dimension"])
def test_only_a_drag_adds_something(root, tool):
    editor = CADEditor(root)
    sketch = editor._sketch
    editor._toolbar.select_tool(tool)
    for end in (100, 103):  # 103 snaps back to 100
        editor._on_sketch_press(SimpleNamespace(x=100, y=100))
        editor._on_sketch_motion(SimpleNamespace(x=end, y=100))
        editor._on_sketch_release(SimpleNamespace(x=end, y=100))
        assert editor._sketch_entities == []
        assert editor._constraints_count == 0
        assert not sketch.find_withtag("user") and not sketch.find_withtag("preview")
        assert editor._draw_start is None

    editor._on_sketch_press(SimpleNamespace(x=100, y=100))
    editor._on_sketch_release(SimpleNamespace(x=140, y=160))
    assert sketch.find_withtag("user")
    assert len(editor._sketch_entities) + editor._constraints_count == 1
