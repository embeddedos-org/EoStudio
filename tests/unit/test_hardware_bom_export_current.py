import csv
import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the hardware editor needs tkinter")

from eostudio.gui.editors import hardware_editor  # noqa: E402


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


def test_every_export_lists_the_current_parts(root, tmp_path, monkeypatch):
    path = tmp_path / "bom.csv"
    monkeypatch.setattr(hardware_editor.filedialog, "asksaveasfilename", lambda **k: str(path))
    editor = hardware_editor.HardwareEditor(root)

    def exported():
        editor._ecsv()
        with open(path, newline="", encoding="utf-8") as f:
            return [(row["Reference"], row["Value"]) for row in csv.DictReader(f)]

    editor._comps.append({"ref": "R1", "val": "10k", "pkg": "0402", "x": 0, "y": 0})
    assert exported() == [("R1", "10k")]
    editor._comps.append({"ref": "C1", "val": "100nF", "pkg": "0402", "x": 0, "y": 0})
    editor._comps[0]["val"] = "22k"
    assert exported() == [("R1", "22k"), ("C1", "100nF")]
