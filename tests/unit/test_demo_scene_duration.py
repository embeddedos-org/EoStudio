"""The animations and waits of a scene add up to its duration."""

import re

import pytest

from eostudio.promo.templates.demo_template import DemoTemplate, TypingSequence, UITransition, create_quick_demo


def _scene_times(demo):
    times = []
    for block in re.split(r"# --- (?:Scene \d+|Final CTA)", demo.to_manim_script())[1:-1]:
        numbers = re.findall(r"run_time=([\d.]+)|self\.wait\((-?[\d.]+)\)", block)
        # A play() without run_time, the intro's FadeOut, takes Manim's default of 1 s.
        default = sum("self.play(" in line and "run_time" not in line for line in block.splitlines())
        times.append(default + sum(float(a or b) for a, b in numbers))
    return times


def test_quick_demo_scenes_last_as_long_as_they_say():
    demo = create_quick_demo("Acme", ["Offline sync", "Search"], url="https://acme.example")
    assert _scene_times(demo) == pytest.approx([scene.duration for scene in demo.scenes], abs=0.02)


def test_intro_without_a_description():
    demo = DemoTemplate("Acme")
    demo.add_scene("Intro", 4.0)
    assert _scene_times(demo) == pytest.approx([4.0])


def test_no_wait_when_the_animations_fill_the_scene():
    demo = DemoTemplate("Acme")
    demo.add_scene("Intro", 2.0)
    demo.add_scene(
        "Typing", 1.0, typing_sequences=[TypingSequence("x" * 40, 0.0)], transitions=[UITransition("a", "b", 0.0)]
    )
    assert [line for line in demo.to_manim_script().splitlines() if "self.wait(" in line] == ["        self.wait(2)"]
