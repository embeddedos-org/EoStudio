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


@pytest.fixture
def canvas(root):
    widget = Canvas2D(root, grid_size=20)
    widget.winfo_width = widget.winfo_height = lambda: 400  # the window is hidden
    return widget


def _positions(canvas, axis):
    lines = [canvas.coords(i) for i in canvas.find_withtag("grid")]
    return sorted(c[axis] for c in lines if c[axis] == c[axis + 2])


def _assert_grid_on_snap_points(canvas):
    for axis in (0, 1):
        positions = _positions(canvas, axis)
        assert len(positions) > 10
        for position in positions:
            world = canvas.screen_to_world(position, position)
            assert canvas.snap_point(*world)[axis] == pytest.approx(world[axis])


def test_grid_is_unchanged_without_pan_and_zoom(canvas):
    canvas._redraw_grid()
    assert _positions(canvas, 0) == _positions(canvas, 1) == list(range(0, 400, 20))


@pytest.mark.parametrize("target", [(7, 13), (-33, -101)])
def test_grid_lines_are_snap_points_after_a_pan(canvas, target):
    canvas._on_pan_start(SimpleNamespace(x=0, y=0))
    canvas._on_pan_move(SimpleNamespace(x=target[0], y=target[1]))
    _assert_grid_on_snap_points(canvas)


@pytest.mark.parametrize("delta, steps", [(120, 2), (-120, 25)])
def test_grid_lines_are_snap_points_after_a_zoom(canvas, delta, steps):
    for _ in range(steps):
        canvas._on_scroll(SimpleNamespace(delta=delta))
    _assert_grid_on_snap_points(canvas)
    first, second = _positions(canvas, 0)[:2]
    assert second - first >= 5


def test_ruler_labels_are_world_coordinates(canvas):
    canvas._on_pan_start(SimpleNamespace(x=0, y=0))
    canvas._on_pan_move(SimpleNamespace(x=7, y=0))
    labels = [canvas.itemcget(i, "text") for i in canvas.find_withtag("ruler") if canvas.type(i) == "text"]
    assert labels[:4] == ["0", "100", "200", "300"]
