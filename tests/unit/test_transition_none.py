"""TransitionType.NONE animates nothing."""

from eostudio.core.prototyping.transitions import ScreenTransition, TransitionType


def test_none_has_no_css_animation():
    css = ScreenTransition("a", "b", TransitionType.NONE).get_css_animation()
    assert css["css_enter"] == css["css_exit"] == "animation: none"
    assert "opacity" not in " ".join(css.values())


def test_none_has_no_framer_motion_animation():
    props = ScreenTransition("a", "b", TransitionType.NONE).generate_framer_motion_props()
    assert props == {"initial": {}, "animate": {}, "exit": {}, "transition": {"duration": 0}}


def test_fade_is_unchanged():
    fade = ScreenTransition("a", "b", TransitionType.FADE)
    assert fade.get_css_animation()["css_enter"] == "animation: fadeIn 0.3s ease-in-out"
    assert fade.generate_framer_motion_props()["initial"] == {"opacity": 0}
