"""AIDesignGeneratorPro.generate_palette() accepts the usual ways to write a hex colour."""

from __future__ import annotations

import pytest

from eostudio.core.ai.generator_pro import AIDesignGeneratorPro


class NoJsonClient:
    def chat(self, messages):
        return "not JSON"


def _primary(color):
    return AIDesignGeneratorPro(NoJsonClient()).generate_palette(color)["primary"]


@pytest.mark.parametrize("color", ["#26e", "26e", "2266ee", "#2266ee"])
def test_all_spellings_give_the_same_palette(color):
    assert _primary(color) == _primary("#2266ee")
    assert _primary(color)["500"] == "#2266ee"


def test_six_digit_colour_is_kept_as_written():
    assert _primary("#2563EB")["500"] == "#2563EB"
