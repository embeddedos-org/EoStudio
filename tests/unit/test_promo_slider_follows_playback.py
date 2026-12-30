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


def test_the_slider_shows_the_current_time(root):
    editor = PromoEditor(root)
    editor.after = lambda *args: None  # step by hand instead of waiting for the timer
    first, second = list_templates()[:2]
    editor._load_template(first)
    editor._playing = True
    for _ in range(30):
        editor._animate()
    assert editor._current_time == pytest.approx(1.0)
    assert editor._time_slider.get() == pytest.approx(100 / editor._compositor.duration)

    editor._time_slider.set(50)
    assert editor._current_time == pytest.approx(editor._compositor.duration / 2)

    editor._load_template(second)
    assert editor._time_slider.get() == 0
