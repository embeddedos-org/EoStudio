import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the colour picker needs tkinter")

from eostudio.gui.widgets.color_picker import ColorPicker  # noqa: E402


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


def test_the_picker_returns_the_colour_it_was_given(root, monkeypatch):
    monkeypatch.setattr(ColorPicker, "_draw_wheel", lambda self: None)  # slow, and not under test
    reported = []
    picker = ColorPicker(root, on_color_change=reported.append)
    colours = ["#123456", "#89b4fa", "#000000", "#ffffff"] + [f"#{v:06x}" for v in range(0, 0xFFFFFF, 40009)]
    for colour in colours:
        picker.set_color(colour)
        assert picker.get_color() == colour
        assert "#{:02x}{:02x}{:02x}".format(*(v.get() for v in (picker._r_var, picker._g_var, picker._b_var))) == colour
    assert reported == colours
