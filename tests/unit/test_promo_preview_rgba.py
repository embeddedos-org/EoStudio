import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the promo editor needs tkinter")

from eostudio.core.video.promo_templates import list_templates  # noqa: E402
from eostudio.gui.editors.promo_editor import PromoEditor  # noqa: E402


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


@pytest.mark.parametrize("template", list_templates(), ids=lambda t: t.name)
def test_every_template_can_be_previewed(root, template):
    editor = PromoEditor(root)
    editor._load_template(template)
    for percent in range(0, 101, 10):
        editor._on_scrub(str(percent))


def test_rgba_text_keeps_its_colour(root):
    editor = PromoEditor(root)
    editor._load_template(list_templates()[0])
    editor._compositor.add_text_layer("tinted", x=10, y=10, color="rgba(10, 20, 30, 0.8)")
    editor._render_preview()
    canvas = editor._preview
    fills = {canvas.itemcget(i, "text"): canvas.itemcget(i, "fill") for i in canvas.find_all() if canvas.type(i) == "text"}
    assert fills["tinted"] == "#0a141e"
