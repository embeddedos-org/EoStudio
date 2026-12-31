import gc
import json
import os
import re
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the UI designer needs tkinter")

from eostudio.gui.editors import ui_designer  # noqa: E402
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


def _exported_screens(designer, path, monkeypatch):
    monkeypatch.setattr(ui_designer.filedialog, "asksaveasfilename", lambda **k: str(path))
    monkeypatch.setattr(ui_designer.messagebox, "showinfo", lambda *a, **k: None)
    designer._export_prototype_html()
    return json.loads(re.search(r"const screens = (.*);", path.read_text())[1])


def test_export_places_components_as_designed(root, tmp_path, monkeypatch):
    designer = UIDesigner(root)
    designer._place_component("button", 200, 100)
    designer._placed[0]["text"] = "Log in"

    comp = _exported_screens(designer, tmp_path / "p.html", monkeypatch)["home"]["components"][0]

    assert comp["label"] == "Log in"
    assert comp["position"] == {"x": 50, "y": 80}  # relative to the phone frame at 150,20
    assert comp["size"] == {"width": 120, "height": 40}


def test_export_includes_changes_made_after_playing(root, tmp_path, monkeypatch):
    designer = UIDesigner(root)
    designer._place_component("button", 200, 100)
    designer._play_prototype()
    designer._place_component("input", 200, 200)
    designer._add_prototype_screen()

    screens = _exported_screens(designer, tmp_path / "p.html", monkeypatch)

    assert list(screens) == ["home", "detail", "settings", "screen 4"]
    assert [c["type"] for c in screens["home"]["components"]] == ["button", "input"]
