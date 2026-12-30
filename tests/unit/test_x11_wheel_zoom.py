import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the widgets needs tkinter")

from eostudio.gui.widgets.canvas_2d import Canvas2D  # noqa: E402
from eostudio.gui.widgets.timeline import TimelineWidget  # noqa: E402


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
def handlers(monkeypatch):
    """Record the bindings, because Tk does not deliver button events to a hidden window."""
    recorded = {}
    original = tk.Canvas.bind

    def bind(self, sequence=None, func=None, add=None):
        if func is not None:
            recorded[self, sequence] = func
        return original(self, sequence, func, add)

    monkeypatch.setattr(tk.Canvas, "bind", bind)
    return recorded


def _turn(handlers, canvas, button):
    handlers[canvas, f"<Button-{button}>"](SimpleNamespace(num=button, delta=0, x=5, y=5))


def test_the_wheel_zooms_the_canvas(root, handlers):
    canvas = Canvas2D(root)
    _turn(handlers, canvas, 4)
    assert canvas.zoom == pytest.approx(1.1)
    _turn(handlers, canvas, 5)
    assert canvas.zoom == pytest.approx(0.99)


def test_the_wheel_zooms_the_timeline(root, handlers):
    widget = TimelineWidget(root)
    start = widget._pixels_per_second
    _turn(handlers, widget._canvas, 4)
    assert widget._pixels_per_second > start
    _turn(handlers, widget._canvas, 5)
    assert widget._pixels_per_second == pytest.approx(start)
