import gc
import os
import sys
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter", reason="the timeline needs tkinter")

from eostudio.core.animation.keyframe import EasingFunction  # noqa: E402
from eostudio.core.animation.timeline import AnimationClip, AnimationTimeline  # noqa: E402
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


def test_the_selected_keyframe_gets_the_chosen_easing(root):
    clip = AnimationClip(target_id="card", duration=1.0)
    track = clip.add_track("x")
    for time in (0.0, 1.0):
        track.add_keyframe(time, 100 * time, EasingFunction.LINEAR)
    timeline = AnimationTimeline(name="demo")
    timeline.add_clip(clip)
    widget = TimelineWidget(root)
    widget.set_timeline(timeline)

    def combobox(parent):
        if parent.winfo_class() == "TCombobox":
            return parent
        return next(filter(None, map(combobox, parent.winfo_children())), None)

    def choose(name):
        combobox(widget).set(name)
        combobox(widget).event_generate("<<ComboboxSelected>>")

    choose("ease_out")  # nothing is selected
    assert [kf.easing for kf in track.keyframes] == [EasingFunction.LINEAR, EasingFunction.LINEAR]

    middle = widget.RULER_HEIGHT + widget.TRACK_HEIGHT // 2
    widget._on_click(SimpleNamespace(x=int(widget._time_to_x(1.0)), y=middle))
    assert combobox(widget).get() == "linear"
    choose("ease_in")
    assert [kf.easing for kf in track.keyframes] == [EasingFunction.LINEAR, EasingFunction.EASE_IN]
