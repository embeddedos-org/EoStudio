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


def test_apply_settings_keeps_added_layers_and_updates_the_text(root):
    editor = PromoEditor(root)
    template = list_templates()[0]
    editor._load_template(template)
    own = len(editor._compositor.layers)
    editor._add_text_layer()
    editor._add_device_layer()
    names = [layer.name for layer in editor._compositor.layers]

    for product in ("Rocket", "Comet"):
        editor._product_name_var.set(product)
        editor._apply_settings()
        assert [layer.name for layer in editor._compositor.layers] == names
        assert any(product in str(layer.content.get("text")) for layer in editor._compositor.layers)
    assert len({layer.id for layer in editor._compositor.layers}) == len(names)
    assert editor._layers_list.size() == len(names)

    editor._load_template(template)
    assert len(editor._compositor.layers) == own
