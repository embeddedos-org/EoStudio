import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the design system dialog needs tkinter")

from eostudio.gui.dialogs.design_system_dialog import DesignSystemDialog  # noqa: E402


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


def _labels(widget):
    for child in widget.winfo_children():
        if isinstance(child, tk.Label):
            yield child
        yield from _labels(child)


def test_dialog_opens_with_the_default_design_system(root):
    dialog = DesignSystemDialog(root)
    dialog.withdraw()
    swatches = {label.cget("text"): label.cget("bg") for label in _labels(dialog)}
    assert swatches["primary"] == "#2563eb"
    assert swatches["ghost"] == dialog.cget("bg")  # transparent: the panel shows through
