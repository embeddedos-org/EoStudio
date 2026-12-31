"""AutoLayout keeps its children's constraints through a save and a load."""

import json

from eostudio.core.ui_flow.auto_layout import AutoLayout, LayoutAlignment, LayoutConstraints, LayoutDirection


def test_constraints_survive_a_round_trip():
    layout = AutoLayout(
        direction=LayoutDirection.ROW,
        children_constraints=[
            LayoutConstraints(fixed_width=200, min_height=0, flex_shrink=0),
            LayoutConstraints(),
            LayoutConstraints(fill_height=True, align_self=LayoutAlignment.CENTER),
        ],
    )
    restored = AutoLayout.from_dict(json.loads(json.dumps(layout.to_dict())))
    assert restored == layout
    sizes = [(50, 30), (50, 30), (50, 30)]
    assert restored.compute_layout(400, 100, sizes) == layout.compute_layout(400, 100, sizes)


def test_data_without_constraints_still_loads():
    data = AutoLayout().to_dict()
    data.pop("children_constraints", None)
    assert AutoLayout.from_dict(data) == AutoLayout()
