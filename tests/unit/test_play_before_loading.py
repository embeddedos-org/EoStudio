import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the editors needs tkinter")

from eostudio.core.animation.timeline import AnimationClip, AnimationTimeline  # noqa: E402
from eostudio.core.video.promo_templates import list_templates  # noqa: E402
from eostudio.gui.editors.promo_editor import PromoEditor  # noqa: E402
from eostudio.gui.widgets.timeline import TimelineWidget  # noqa: E402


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


def test_promo_editor_plays_on_the_first_click_after_loading(root):
    editor = PromoEditor(root)
    editor._toggle_play()
    assert editor._playing is False
    editor._load_template(list_templates()[0])
    editor._toggle_play()
    assert editor._playing is True
    assert editor._current_time > 0
    editor._toggle_play()
    assert editor._playing is False


def test_timeline_plays_on_the_first_click_after_loading(root):
    widget = TimelineWidget(root)
    widget._toggle_play()
    assert widget._playing is False
    assert widget._play_btn.cget("text") == "\u25b6"

    timeline = AnimationTimeline(name="demo")
    clip = AnimationClip(target_id="card", duration=1.0)
    clip.add_track("x").add_keyframe(1.0, 1.0)
    timeline.add_clip(clip)
    widget.set_timeline(timeline)
    widget._toggle_play()
    assert widget._playing is True
    assert widget._play_btn.cget("text") == "\u23f8"
    assert widget._current_time > 0
