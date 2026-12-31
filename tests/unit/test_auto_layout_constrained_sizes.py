"""AutoLayout must place children by the size their constraints give them."""

from __future__ import annotations

import pytest

from eostudio.core.ui_flow.auto_layout import (
    AutoLayout,
    LayoutAlignment,
    LayoutConstraints,
    LayoutDirection,
    LayoutDistribution,
)


def test_fixed_width_pushes_the_next_child() -> None:
    layout = AutoLayout(
        direction=LayoutDirection.ROW, gap=10, children_constraints=[LayoutConstraints(fixed_width=200)]
    )

    assert layout.compute_layout(500, 100, [(50, 20), (50, 20)]) == [(0, 0, 200, 20), (210, 0, 50, 20)]


def test_fixed_height_counts_when_children_are_distributed() -> None:
    layout = AutoLayout(
        distribution=LayoutDistribution.END, gap=0, children_constraints=[LayoutConstraints(fixed_height=60)]
    )

    assert layout.compute_layout(100, 100, [(10, 10), (10, 10)]) == [(0, 30, 10, 60), (0, 90, 10, 10)]


@pytest.mark.parametrize("alignment", [LayoutAlignment.START, LayoutAlignment.CENTER, LayoutAlignment.END])
def test_child_that_fills_the_width_stays_inside(alignment: LayoutAlignment) -> None:
    layout = AutoLayout(alignment=alignment, children_constraints=[LayoutConstraints(fill_width=True)])

    assert layout.compute_layout(500, 100, [(50, 20)]) == [(0, 0, 500, 20)]


def test_fixed_cross_size_is_centered() -> None:
    layout = AutoLayout(alignment=LayoutAlignment.CENTER, children_constraints=[LayoutConstraints(fixed_width=100)])

    assert layout.compute_layout(500, 100, [(50, 20)]) == [(200, 0, 100, 20)]
