import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the UI designer needs tkinter")

from eostudio.gui.editors.ui_designer import UIDesigner  # noqa: E402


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


def test_editing_position_moves_the_component(root):
    designer = UIDesigner(root)
    designer._place_component("button", 200, 100)
    designer._selected_idx = 0
    designer._show_comp_properties(designer._placed[0])

    # The panel calls on_change(section, key, (axis index, value)) for vector fields.
    designer._properties._fire_change("position", (0, 50.0))
    designer._properties._fire_change("position", (1, 60.0))
    designer._properties._fire_change("position", (2, 70.0))

    assert (designer._placed[0]["x"], designer._placed[0]["y"]) == (50.0, 60.0)
    assert designer._canvas.coords(designer._canvas.find_withtag("comp")[0])[:2] == [50.0, 60.0]
