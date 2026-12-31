"""The Zephyr CMakeLists.txt builds a source file that the project contains."""

from __future__ import annotations

import re

from eostudio.codegen.hardware import FirmwareGenerator


def test_target_sources_exist():
    files = FirmwareGenerator({"name": "board"}, "zephyr").generate()
    sources = re.search(r"target_sources\(app PRIVATE ([^)]+)\)", files["CMakeLists.txt"]).group(1).split()
    assert sources
    assert [s for s in sources if s not in files] == []
