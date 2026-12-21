import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the properties panel needs tkinter")

from eostudio.gui.editors.ui_designer import UIDesigner  # noqa: E402
from eostudio.gui.widgets.properties import PropertiesPanel  # noqa: E402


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
def commit(monkeypatch):
    """Type text into an entry of a panel and press Return, without needing keyboard focus."""
    handlers = {}
    bind = tk.Entry.bind

    def record(self, sequence=None, func=None, add=None):
        handlers[str(self)] = func
        return bind(self, sequence, func, add)

    monkeypatch.setattr(tk.Entry, "bind", record)

    def _commit(panel, key, text):
        entry = panel._widgets[key]
        entry.delete(0, tk.END)
        entry.insert(0, text)
        handlers[str(entry)](None)

    return _commit


def test_numbers_come_back_as_numbers(root, commit):
    changes = []
    panel = PropertiesPanel(root, on_change=lambda section, key, value: changes.append((key, value)))
    panel.show_properties("Button", {"width": 120, "opacity": 0.5, "text": "OK"})

    commit(panel, "width", "200")
    commit(panel, "opacity", "0.75")
    commit(panel, "width", "wide")  # not a number: ignored, as for position
    commit(panel, "text", "42")

    assert changes == [("width", 200), ("opacity", 0.75), ("text", "42")]


def test_designer_resizes_the_selected_component(root, commit):
    designer = UIDesigner(root)
    designer._place_component("button", 200, 100)
    designer._selected_idx = 0
    designer._show_comp_properties(designer._placed[0])

    commit(designer._properties, "width", "200")

    x0, _y0, x1, _y1 = designer._canvas.coords(designer._canvas.find_withtag("comp")[0])
    assert (x0, x1) == (200.0, 400.0)
