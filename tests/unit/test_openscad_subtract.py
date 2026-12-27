"""Components marked "operation": "subtract" are cut out of the OpenSCAD model."""

from __future__ import annotations

from eostudio.codegen.openscad import OpenSCADGenerator
from eostudio.templates.samples import get_template

PLATE = {"type": "cube", "size": [60, 40, 5]}
HOLE = {"type": "cylinder", "radius": 3, "height": 5, "position": [15, 10, 0], "operation": "subtract"}


def _block(code, opening):
    """Return the text between the braces that follow *opening*."""
    start = code.index(opening) + len(opening)
    depth = 1
    for i in range(start, len(code)):
        depth += {"{": 1, "}": -1}.get(code[i], 0)
        if depth == 0:
            return code[start:i]
    raise AssertionError("unbalanced braces")


def test_hole_is_subtracted_from_the_plate():
    body = _block(OpenSCADGenerator().generate([HOLE, PLATE]), "difference() {")
    solids = _block(body, "union() {")
    assert "cube([60, 40, 5]);" in solids
    assert "cylinder" not in solids
    assert "cylinder(h=5, r=3);" in body


def test_bracket_template_has_four_holes():
    code = OpenSCADGenerator().generate(get_template("mechanical-part").components)
    body = _block(code, "difference() {")
    assert body.count("cylinder(") == 4
    assert "cylinder(" not in _block(body, "union() {")


def test_model_without_cuts_is_unchanged():
    code = OpenSCADGenerator().generate([PLATE, {"type": "sphere", "radius": 2}])
    assert "difference" not in code
    assert "union" not in code
    assert "cube([60, 40, 5]);" in code and "sphere(r=2);" in code
