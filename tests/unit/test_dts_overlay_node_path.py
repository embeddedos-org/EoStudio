"""to_overlay() turns a node path into a reference."""

from __future__ import annotations

import re

from eostudio.codegen.device_tree import DeviceTreeGenerator


def _nodes(*paths):
    overlay = DeviceTreeGenerator.to_overlay([{"path": p, "status": "okay"} for p in paths])
    return re.findall(r"^(\S+) \{$", overlay, re.M)


def test_path_becomes_a_path_reference():
    assert _nodes("/soc/spi@40003000") == ["&{/soc/spi@40003000}"]


def test_labels_root_and_references_are_kept():
    assert _nodes("&uart0", "/", "&{/soc/spi@40003000}") == ["&uart0", "/", "&{/soc/spi@40003000}"]
