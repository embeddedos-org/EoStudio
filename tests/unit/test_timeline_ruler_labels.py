import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the timeline needs tkinter")

from eostudio.core.animation.timeline import AnimationTimeline  # noqa: E402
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


def test_every_second_in_view_is_labelled_at_every_zoom(root):
    widget = TimelineWidget(root)
    canvas = widget._canvas
    canvas.winfo_width = lambda: 900  # the window is hidden
    widget.set_timeline(AnimationTimeline(name="demo"))

    levels = []
    for _ in range(12):
        widget._zoom_out()
    while widget._pixels_per_second not in levels:
        scale = widget._pixels_per_second
        levels.append(scale)
        labels = {canvas.itemcget(i, "text"): canvas.coords(i)[0] for i in canvas.find_all() if canvas.type(i) == "text"}
        assert labels == {f"{s}.0s": pytest.approx(s * scale) for s in range(int(900 / scale) + 1)}
        ticks = [canvas.coords(i) for i in canvas.find_all() if canvas.type(i) == "line"]
        xs = sorted(c[0] for c in ticks if c[0] == c[2] and c[3] == widget.RULER_HEIGHT)
        assert min(b - a for a, b in zip(xs, xs[1:])) >= 59.9
        widget._zoom_in()
    assert levels[0] == widget.MIN_PIXELS_PER_SECOND
    assert levels[-1] == widget.MAX_PIXELS_PER_SECOND
