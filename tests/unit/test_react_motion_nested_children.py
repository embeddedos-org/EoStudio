"""The animated React exports must show what is inside cards, containers and lists."""

import re

import pytest

from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.core.animation.timeline import AnimationTimeline

COMPONENTS = [
    {
        "type": "Card",
        "label": "Order",
        "children": [
            {"type": "Text", "label": "Total: 12"},
            {"type": "Container", "children": [{"type": "Button", "label": "Pay"}, {"type": "Input", "label": "Code"}]},
        ],
    },
    {"type": "Text", "label": "Thanks"},
]


def _screen(library, components):
    return ReactMotionGenerator(library).generate(AnimationTimeline(), components)["src/screens/Home.jsx"]


@pytest.mark.parametrize("library", ["framer-motion", "gsap"])
def test_nested_components_are_exported_in_order(library):
    source = _screen(library, COMPONENTS)
    positions = [source.find(text) for text in ("Order", "Total: 12", "Pay", "Code", "Thanks")]

    assert -1 not in positions
    assert positions == sorted(positions)
    assert re.search(r"<(motion\.)?button [^\n]*>Pay</", source)


@pytest.mark.parametrize("library", ["framer-motion", "gsap"])
def test_elements_stay_balanced(library):
    source = _screen(library, COMPONENTS)

    for tag in ("div", "p", "AnimatedComponent", "motion.div", "motion.button"):
        opened = [text for text in re.findall(rf"<{re.escape(tag)}(?: [^\n]*?)?>", source) if not text.endswith("/>")]
        assert len(opened) == source.count(f"</{tag}>"), tag


def test_framer_group_class_exists():
    files = ReactMotionGenerator().generate(AnimationTimeline(), COMPONENTS)
    used = set(re.findall(r"styles\.(\w+)", files["src/screens/Home.jsx"]))

    assert {"card", "group", "button"} <= used
    assert all(f".{name} {{" in files["src/screens/Home.module.css"] for name in used)


def test_flat_designs_are_unchanged():
    source = _screen("framer-motion", [{"type": "Card", "label": "Total"}])

    assert "<motion.div className={styles.card} whileHover=" in source
    assert "styles.group" not in source
