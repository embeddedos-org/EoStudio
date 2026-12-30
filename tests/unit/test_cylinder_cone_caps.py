"""Cylinders and cones are closed solids: every edge has two faces."""

from __future__ import annotations

import math
from collections import Counter

import pytest

from eostudio.core.geometry.primitives import create_cone, create_cylinder


def _prism_base_area(radius, segments):
    return segments / 2 * radius**2 * math.sin(2 * math.pi / segments)


def _volume(mesh):
    v = mesh.vertices
    return sum(v[f.v0].dot(v[f.v1].cross(v[f.v2])) for f in mesh.faces) / 6


@pytest.mark.parametrize("create", [create_cylinder, create_cone])
@pytest.mark.parametrize("segments", [3, 16])
def test_every_edge_is_used_once_in_each_direction(create, segments):
    mesh = create(1.5, 2.0, segments=segments)
    edges = Counter(e for f in mesh.faces for e in ((f.v0, f.v1), (f.v1, f.v2), (f.v2, f.v0)))
    assert set(edges.values()) == {1}
    assert all((b, a) in edges for a, b in edges)


@pytest.mark.parametrize("segments", [3, 16])
def test_volume(segments):
    prism = _prism_base_area(1.5, segments) * 2.0
    assert _volume(create_cylinder(1.5, 2.0, segments)) == pytest.approx(prism)
    assert _volume(create_cone(1.5, 2.0, segments)) == pytest.approx(prism / 3)
