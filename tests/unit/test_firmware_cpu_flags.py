"""Firmware build files select the CPU of the board."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


def _files(**board):
    return FirmwareGenerator({"name": "board", **board}, "baremetal").generate()


@pytest.mark.parametrize(
    ("cpu", "core"),
    [
        ("cortex-m0plus", "cortex-m0plus"),
        ("Cortex-M0+", "cortex-m0plus"),
        ("arm,cortex-m7", "cortex-m7"),
        ("cortex-m33", "cortex-m33"),
        ("cortex-m4", "cortex-m4"),
        ("STM32F407VG", "cortex-m4"),
    ],
)
def test_arm_core(cpu, core):
    files = _files(cpu=cpu)
    for name in ("Makefile", "CMakeLists.txt"):
        assert re.findall(r"-mcpu=(\S+) -mthumb", files[name]) == [core]
    assert f".cpu {core}\n" in files["startup.s"]


def test_riscv_gets_no_arm_flags():
    files = _files(arch="riscv", cpu="rv32imac")
    assert "riscv64-unknown-elf-gcc" in files["Makefile"]
    for name in ("Makefile", "CMakeLists.txt"):
        assert "-mcpu" not in files[name] and "-mthumb" not in files[name]


def test_startup_has_no_post_indexed_access():
    # Cortex-M0 and M0+ do not have this addressing mode.
    assert not re.search(r"\], #\d", _files(cpu="cortex-m0")["startup.s"])
