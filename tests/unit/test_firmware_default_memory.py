"""A board that lists no memory gets the default FLASH/SRAM map."""

from __future__ import annotations

import json
import re

import pytest

from eostudio.codegen import generate_code
from eostudio.codegen.hardware import FirmwareGenerator


def _regions(linker_script):
    defined = set(re.findall(r"^\s*(\w+) \(\w+\) : ORIGIN", linker_script, re.M))
    used = set(re.findall(r"> ?(\w+)", linker_script)) | set(re.findall(r"ORIGIN\((\w+)\)", linker_script))
    return defined, used


@pytest.mark.parametrize("target", ["eos", "baremetal", "freertos"])
def test_project_without_a_board_config_links(target, tmp_path):
    project = tmp_path / "lamp.EoStudio"
    project.write_text(json.dumps({"name": "lamp"}), encoding="utf-8")
    files = generate_code(str(project), f"firmware-{target}", str(tmp_path / "fw"))
    defined, used = _regions(files["linker.ld"])
    assert used == {"FLASH", "SRAM"}
    assert used <= defined
    assert "FLASH_BASE" in files["board.h"]


def test_empty_memory_gives_freertos_a_heap():
    config = FirmwareGenerator({"name": "b", "memory": []}, "freertos").generate()["FreeRTOSConfig.h"]
    assert "configTOTAL_HEAP_SIZE             (65536)" in config


def test_configured_memory_is_kept():
    memory = [{"name": "FLASH", "base": 0, "size": 0x1000}, {"name": "SRAM", "base": 0x10000000, "size": 0x800}]
    script = FirmwareGenerator({"name": "b", "memory": memory}, "baremetal").generate()["linker.ld"]
    assert "SRAM (rwx) : ORIGIN = 0x10000000, LENGTH = 0x00000800" in script
