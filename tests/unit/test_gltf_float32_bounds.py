"""glTF position bounds must equal the 32-bit values in the buffer."""

import base64
import struct

from eostudio.core.geometry.primitives import Face, Mesh, Vec3
from eostudio.formats.gltf import GLTFExporter


def test_bounds_equal_the_stored_positions():
    vertices = [Vec3(0.1, -0.3, 1.7), Vec3(0.7, 0.2, -0.9), Vec3(-0.6, 1.1, 0.4)]
    doc = GLTFExporter().export_dict(Mesh(vertices=vertices, faces=[Face(0, 1, 2)], name="tri"))

    data = base64.b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    stored = list(struct.iter_unpack("<3f", data[: doc["bufferViews"][0]["byteLength"]]))

    assert doc["accessors"][0]["min"] == [min(axis) for axis in zip(*stored)]
    assert doc["accessors"][0]["max"] == [max(axis) for axis in zip(*stored)]
