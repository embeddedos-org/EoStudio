"""String properties are quoted, also when the string is a node path."""

from __future__ import annotations

import pytest

from eostudio.codegen.device_tree import DeviceTreeGenerator


def _dts(**config):
    return DeviceTreeGenerator.to_dts(DeviceTreeGenerator.from_board_config({"name": "board", **config}))


def test_node_paths_are_quoted():
    path = "/soc/uart0@40011000"
    dts = _dts(chosen={"stdout-path": path + ":115200n8"}, aliases={"serial0": path})
    assert f'stdout-path = "{path}:115200n8";' in dts
    assert f'serial0 = "{path}";' in dts


@pytest.mark.parametrize("value", ["&uart0", "/bits/ 8 <0x1 0x2>", '/incbin/("firmware.bin")'])
def test_references_and_directives_are_written_as_they_are(value):
    assert f"\tvalue = {value};" in _dts(chosen={"value": value})
