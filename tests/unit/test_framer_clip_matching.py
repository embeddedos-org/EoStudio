"""A clip must reach the component it targets, whatever the screen is called."""

import re

from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.core.animation.presets import get_preset
from eostudio.core.animation.timeline import AnimationTimeline

COMPONENTS = [
    {"type": "Text", "label": "Title", "id": "title"},
    {"type": "Button", "label": "Buy", "id": "buy"},
]


def _animations(screen_name, components=COMPONENTS):
    timeline = AnimationTimeline(name="t")
    timeline.add_clip(get_preset("scaleIn").apply("buy", delay=0.4))
    screens = [{"name": screen_name, "components": components}]
    files = ReactMotionGenerator().generate(timeline, components, screens)
    source = files[f"src/screens/{screen_name}.jsx"]
    return re.findall(r'<AnimatedComponent preset="(\w+)" delay=\{([\d.]+)\}', source)


def test_clip_is_applied_to_the_component_it_targets():
    assert _animations("Home") == [("fadeInUp", "0.0"), ("scaleIn", "0.4")]


def test_screen_name_does_not_change_the_result():
    assert _animations("Buy") == _animations("Home")


def test_untargeted_components_keep_the_default_animation():
    assert _animations("Home", COMPONENTS[:1]) == [("fadeInUp", "0.0")]
