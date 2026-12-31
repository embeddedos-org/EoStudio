"""Children that do not fit must overflow with their gap, not overlap."""

from __future__ import annotations

import pytest

from eostudio.core.ui_flow.auto_layout import AutoLayout, LayoutDirection, LayoutDistribution

SPACED = [LayoutDistribution.SPACE_BETWEEN, LayoutDistribution.SPACE_AROUND, LayoutDistribution.SPACE_EVENLY]


@pytest.mark.parametrize("distribution", SPACED)
def test_overflowing_children_keep_their_gap(distribution: LayoutDistribution) -> None:
    layout = AutoLayout(direction=LayoutDirection.ROW, distribution=distribution, gap=10)

    boxes = layout.compute_layout(100, 50, [(50, 20)] * 3)

    assert [box[0] for box in boxes] == [0, 60, 120]


@pytest.mark.parametrize("distribution", SPACED)
def test_reversed_children_overflow_at_the_other_end(distribution: LayoutDistribution) -> None:
    layout = AutoLayout(direction=LayoutDirection.ROW_REVERSE, distribution=distribution, gap=10)

    boxes = layout.compute_layout(100, 50, [(50, 20)] * 3)

    assert [box[0] for box in boxes] == [50, -10, -70]


@pytest.mark.parametrize("distribution", SPACED)
def test_children_that_just_fit_are_unchanged(distribution: LayoutDistribution) -> None:
    layout = AutoLayout(direction=LayoutDirection.ROW, distribution=distribution, gap=10)

    boxes = layout.compute_layout(170, 50, [(50, 20)] * 3)

    assert [box[0] for box in boxes] == [0, 60, 120]
