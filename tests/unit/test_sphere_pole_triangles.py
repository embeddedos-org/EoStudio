"""Every triangle of a sphere has an area, and the sphere is still closed."""

from __future__ import annotations

import math
from collections import Counter

import pytest

from eostudio.core.geometry.primitives import create_sphere


@pytest.mark.parametrize(("segments", "rings"), [(3, 2), (16, 12)])
def test_no_degenerate_faces(segments, rings):
    mesh = create_sphere(1.0, segments, rings)
    v = mesh.vertices
    assert len(mesh.faces) == 2 * segments * (rings - 1)
    assert min((v[f.v1] - v[f.v0]).cross(v[f.v2] - v[f.v0]).length() for f in mesh.faces) > 1e-6
    assert {i for f in mesh.faces for i in (f.v0, f.v1, f.v2)} == set(range(len(v)))


def test_sphere_is_closed():
    mesh = create_sphere(1.0, 64, 48)

    def point(i):
        p = mesh.vertices[i]
        return round(p.x, 9) + 0.0, round(p.y, 9) + 0.0, round(p.z, 9) + 0.0

    edges = Counter(
        frozenset((point(a), point(b)))
        for f in mesh.faces
        for a, b in ((f.v0, f.v1), (f.v1, f.v2), (f.v2, f.v0))
    )
    assert set(edges.values()) == {2}
    v = mesh.vertices
    volume = sum(v[f.v0].dot(v[f.v1].cross(v[f.v2])) for f in mesh.faces) / 6
    assert volume == pytest.approx(4 / 3 * math.pi, rel=0.01)
