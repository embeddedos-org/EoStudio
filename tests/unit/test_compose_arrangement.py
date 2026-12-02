"""Regression test: Column must use verticalArrangement, not horizontalArrangement.

Jetpack Compose's Row uses horizontalArrangement and Column uses
verticalArrangement.  The codegen was emitting horizontalArrangement
for both, which is a compile error on Column.
"""

from eostudio.codegen.compose import ComposeGenerator


def test_column_uses_vertical_arrangement():
    gen = ComposeGenerator()
    components = [
        {
            "type": "Container",
            "direction": "column",
            "children": [{"type": "Label", "properties": {"text": "A"}}],
        }
    ]
    code = gen._render_composables(components, indent=0)
    assert "Column(" in code
    assert "verticalArrangement" in code, (
        "Column must use verticalArrangement, got horizontalArrangement"
    )
    assert "horizontalArrangement" not in code


def test_row_uses_horizontal_arrangement():
    gen = ComposeGenerator()
    components = [
        {
            "type": "Container",
            "direction": "row",
            "children": [{"type": "Label", "properties": {"text": "A"}}],
        }
    ]
    code = gen._render_composables(components, indent=0)
    assert "Row(" in code
    assert "horizontalArrangement" in code
    assert "verticalArrangement" not in code
