"""import_stl() must read ASCII STL files that other programs write."""

from __future__ import annotations

from pathlib import Path

from eostudio.core.geometry.primitives import Vec3
from eostudio.formats.stl import import_stl

TRIANGLE = """solid part
  facet normal 0 0 1
    outer loop
      vertex 0 0 0
      vertex 1.5E+1 0 0
      vertex 0 1 0
    endloop
  endfacet
endsolid part
"""


def test_upper_case_keywords(tmp_path: Path) -> None:
    path = tmp_path / "upper.stl"
    path.write_text(TRIANGLE.upper(), encoding="ascii")

    mesh = import_stl(str(path))

    assert len(mesh.faces) == 1
    assert mesh.vertices[1] == Vec3(15.0, 0.0, 0.0)


def test_name_that_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "latin1.stl"
    path.write_bytes(TRIANGLE.replace("part", "W\u00fcrfel").encode("latin-1"))

    assert len(import_stl(str(path)).faces) == 1
