"""Regression test: Column must use verticalArrangement, not horizontalArrangement.

Jetpack Compose's Row uses horizontalArrangement and Column uses
verticalArrangement.  The codegen was emitting horizontalArrangement
for both, which is a compile error on Column.

These drive ``ComposeGenerator.generate`` rather than the private
``_render_composables`` helper, so they cover the source a caller actually
receives (TESTING.md: "Test behaviour through the public interface, not
private internals").
"""

from eostudio.codegen.compose import ComposeGenerator


def _screen_source(direction: str) -> str:
    """Generate a one-screen project and return its Kotlin screen source."""
    components = [
        {
            "type": "Container",
            "direction": direction,
            "children": [{"type": "Text", "label": "A"}],
        }
    ]
    files = ComposeGenerator().generate(components, [{"name": "Home", "components": components}])
    assert "screens/HomeScreen.kt" in files, sorted(files)
    return files["screens/HomeScreen.kt"]


def test_column_uses_vertical_arrangement():
    code = _screen_source("column")
    assert "Column(" in code
    assert "verticalArrangement" in code, "Column must use verticalArrangement, got horizontalArrangement"
    assert "horizontalArrangement" not in code


def test_row_uses_horizontal_arrangement():
    code = _screen_source("row")
    assert "Row(" in code
    assert "horizontalArrangement" in code
    # The screen's own outer wrapper is a Column, so verticalArrangement is
    # legitimately present; what must not happen is the Row carrying it.
    row_block = code[code.index("Row(") :]
    assert "verticalArrangement" not in row_block[: row_block.index(") {")]


def test_row_and_column_do_not_share_an_arrangement_parameter():
    """The bug emitted one parameter for both, so the two must differ."""
    column_code = _screen_source("column")
    row_code = _screen_source("row")
    assert column_code != row_code
    assert column_code.count("horizontalArrangement") == 0
    assert row_code.count("horizontalArrangement") == 1
