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


@pytest.fixture(autouse=True)
def no_wheel(monkeypatch):
    monkeypatch.setattr(ColorPicker, "_draw_wheel", lambda self: None)  # slow, and not under test


def test_three_digit_colours(root):
    assert ColorPicker(root, initial_color="#fff").get_color() == "#ffffff"

    reported = []
    picker = ColorPicker(root, initial_color="#123456", on_color_change=reported.append)
    assert picker.get_color() == "#123456"
    picker.set_color("#0F0")
    picker._hex_var.set("a1c")
    picker._on_hex_entry(None)
    assert reported == ["#00ff00", "#aa11cc"]
    assert picker.get_color() == "#aa11cc"
