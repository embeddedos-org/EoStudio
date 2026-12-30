"""Both DXF exporters write the coordinates they are given, in either key style."""

from __future__ import annotations

import pytest

from eostudio.formats.dxf import DXFExporter, export_dxf, import_dxf

FLAT = [
    {"type": "LINE", "layer": "0", "x1": 1.0, "y1": 2.0, "z1": 3.0, "x2": 4.0, "y2": 5.0, "z2": 6.0},
    {"type": "CIRCLE", "layer": "holes", "cx": 1.0, "cy": 2.0, "cz": 3.0, "radius": 4.0},
    {"type": "ARC", "layer": "0", "cx": 1.0, "cy": 2.0, "cz": 3.0, "radius": 4.0, "start_angle": 5.0, "end_angle": 6.0},
    {"type": "POINT", "layer": "0", "x": 1.0, "y": 2.0, "z": 3.0},
]
POINTS = [
    {"type": "line", "start": [1, 2, 3], "end": (4, 5, 6)},
    {"type": "circle", "layer": "holes", "center": [1, 2, 3], "radius": 4},
    {"type": "arc", "center": [1, 2, 3], "radius": 4, "start_angle": 5, "end_angle": 6},
    {"type": "point", "x": 1, "y": 2, "z": 3},
]


def _via_function(entities, path):
    export_dxf(entities, str(path))


def _via_class(entities, path):
    path.write_text(DXFExporter().export(entities), encoding="utf-8")


@pytest.mark.parametrize("write", [_via_function, _via_class])
@pytest.mark.parametrize("entities", [FLAT, POINTS])
def test_entities_survive_a_round_trip(write, entities, tmp_path):
    path = tmp_path / "drawing.dxf"
    write(entities, path)
    assert import_dxf(str(path)) == FLAT


def test_two_dimensional_points_get_z_zero(tmp_path):
    path = tmp_path / "drawing.dxf"
    _via_class([{"type": "line", "start": [1, 2], "end": [3, 4]}], path)
    (line,) = import_dxf(str(path))
    assert (line["x1"], line["y1"], line["z1"]) == (1.0, 2.0, 0.0)
    assert (line["x2"], line["y2"], line["z2"]) == (3.0, 4.0, 0.0)
