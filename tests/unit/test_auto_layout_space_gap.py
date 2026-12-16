"""AutoLayout space-around / space-evenly must keep `gap` between children.

to_css() emits `gap` together with `justify-content`, and CSS flexbox keeps
the gap between items and shares out only the space left after it.
compute_layout() has to place the children where that CSS puts them.
"""

import random

import pytest

from eostudio.core.ui_flow.auto_layout import AutoLayout, LayoutDirection, LayoutDistribution


def _row(distribution, gap):
    return AutoLayout(direction=LayoutDirection.ROW, distribution=distribution, gap=gap)


class TestSpaceDistributionKeepsGap:
    def test_space_around_worked_example(self):
        # 100 wide, two 20-wide children, gap 8: 52 left over, 26 around each
        # child, so 13 before the first and after the last.
        boxes = _row(LayoutDistribution.SPACE_AROUND, 8).compute_layout(100, 30, [(20, 10), (20, 10)])
        assert [b[0] for b in boxes] == pytest.approx([13.0, 67.0])

    def test_space_evenly_worked_example(self):
        # 52 left over after the gap, shared into 3 equal spaces.
        boxes = _row(LayoutDistribution.SPACE_EVENLY, 8).compute_layout(100, 30, [(20, 10), (20, 10)])
        assert [b[0] for b in boxes] == pytest.approx([52 / 3, 52 / 3 + 20 + 8 + 52 / 3])

    @pytest.mark.parametrize("distribution", [LayoutDistribution.SPACE_AROUND, LayoutDistribution.SPACE_EVENLY])
    def test_zero_gap_is_unchanged(self, distribution):
        around = distribution == LayoutDistribution.SPACE_AROUND
        boxes = _row(distribution, 0).compute_layout(100, 30, [(20, 10), (20, 10)])
        assert [b[0] for b in boxes] == pytest.approx([15.0, 65.0] if around else [20.0, 60.0])

    @pytest.mark.parametrize("seed", range(50))
    @pytest.mark.parametrize("distribution", [LayoutDistribution.SPACE_AROUND, LayoutDistribution.SPACE_EVENLY])
    @pytest.mark.parametrize("direction", [LayoutDirection.ROW, LayoutDirection.COLUMN])
    def test_children_fit_and_spacing_matches_css(self, seed, distribution, direction):
        rng = random.Random(seed)
        n = rng.randint(2, 6)
        sizes = [(rng.uniform(5, 40), rng.uniform(5, 40)) for _ in range(n)]
        gap = rng.uniform(1, 20)
        horizontal = direction == LayoutDirection.ROW
        main = [s[0] if horizontal else s[1] for s in sizes]
        avail = sum(main) + gap * (n - 1) + rng.uniform(0, 200)  # content always fits
        layout = AutoLayout(direction=direction, distribution=distribution, gap=gap)
        boxes = layout.compute_layout(avail, avail, sizes)
        pos = [b[0] if horizontal else b[1] for b in boxes]

        free = avail - sum(main) - gap * (n - 1)
        space = free / n if distribution == LayoutDistribution.SPACE_AROUND else free / (n + 1)
        lead = space / 2 if distribution == LayoutDistribution.SPACE_AROUND else space

        assert pos[0] == pytest.approx(lead)
        for i in range(n - 1):
            # every gap between neighbours is `gap` plus the shared space
            assert pos[i + 1] - (pos[i] + main[i]) == pytest.approx(gap + space)
        # nothing runs past the end; the trailing space mirrors the leading one
        assert avail - (pos[-1] + main[-1]) == pytest.approx(lead)
