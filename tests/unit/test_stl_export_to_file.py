"""STLExporter.export_to_file() writes the files the documentation describes."""

from __future__ import annotations

import pytest

from eostudio.core.geometry.primitives import create_cube
from eostudio.formats.stl import STLExporter, import_stl


@pytest.mark.parametrize("options", [{}, {"binary": True}])
def test_export_to_file(tmp_path, options):
    path = tmp_path / "parts" / "cube.stl"
    exporter = STLExporter()
    exporter.export_to_file(create_cube(10.0), str(path), **options)

    mesh = import_stl(str(path))
    assert len(mesh.faces) == 12
    assert max(v.x for v in mesh.vertices) == 5.0
    if options:
        assert path.read_bytes() == exporter.export_binary(create_cube(10.0))
    else:
        assert path.read_text(encoding="utf-8") == exporter.export_ascii(create_cube(10.0))
