import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the 2D canvas needs tkinter")

from eostudio.gui.widgets.canvas_2d import Canvas2D  # noqa: E402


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


def _world(canvas, item):
    coords = canvas.coords(item)
    points = [canvas.screen_to_world(x, y) for x, y in zip(coords[::2], coords[1::2])]
    return [value for point in points for value in point]


def test_items_keep_their_world_coordinates(root):
    canvas = Canvas2D(root)
    line = canvas.draw_line(100, 100, 200, 140)
    text = canvas.draw_text(50, 60, "label", tag="preview")

    canvas._on_pan_start(SimpleNamespace(x=10, y=10))
    canvas._on_pan_move(SimpleNamespace(x=60, y=40))
    canvas._on_pan_move(SimpleNamespace(x=65, y=20))
    assert _world(canvas, line) == pytest.approx([100, 100, 200, 140])
    assert _world(canvas, text) == pytest.approx([50, 60])

    for delta in (120, 120, -120):
        canvas._on_scroll(SimpleNamespace(delta=delta))
    assert _world(canvas, line) == pytest.approx([100, 100, 200, 140])


def test_items_stay_in_step_at_the_zoom_limit(root):
    canvas = Canvas2D(root)
    line = canvas.draw_line(1, 1, 2, 2)
    for _ in range(60):
        canvas._on_scroll(SimpleNamespace(delta=120))
    assert canvas.zoom == 20.0
    assert _world(canvas, line) == pytest.approx([1, 1, 2, 2])
