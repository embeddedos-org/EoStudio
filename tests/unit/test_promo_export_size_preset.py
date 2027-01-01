import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the promo editor needs tkinter")

from eostudio.core.video.promo_templates import list_templates  # noqa: E402
from eostudio.gui.editors import promo_editor  # noqa: E402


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
def export(root, monkeypatch):
    shown = []
    monkeypatch.setattr(promo_editor, "messagebox", SimpleNamespace(showinfo=lambda title, text: shown.append(text)))
    monkeypatch.setattr(promo_editor, "filedialog", SimpleNamespace(asksaveasfilename=lambda **kw: "promo.mp4"))
    editor = promo_editor.PromoEditor(root)
    editor._load_template(list_templates()[0])

    def run(preset=None):
        if preset:
            editor._preset_var.set(preset)
        editor._export_video()
        compositor = editor._compositor
        return shown[-1], f"{compositor.width}x{compositor.height}"

    return run


def test_the_size_of_the_template_is_the_default(export):
    text, size = export()
    assert f"-s {size} " in text and f"Resolution: {size}\n" in text


@pytest.mark.parametrize("preset, expected", [("social_square", "1080x1080"), ("youtube_thumb", "1280x720")])
def test_a_preset_sets_the_size(export, preset, expected):
    _, before = export()
    text, after = export(preset)
    assert f"-s {expected} " in text and f"Resolution: {expected}\n" in text
    assert after == before != expected  # the loaded template itself is not changed
