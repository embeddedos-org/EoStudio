"""Peripheral interrupts match the #interrupt-cells of the board's controller."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.device_tree import DeviceTreeGenerator


def _dts(arch, **uart):
    uart = {"type": "uart", "name": "uart0", "base": 0x40011000, **uart}
    root = DeviceTreeGenerator.from_board_config({"name": "board", "arch": arch, "peripherals": [uart]})
    return DeviceTreeGenerator.to_dts(root)


@pytest.mark.parametrize(
    ("arch", "controller", "specifier"),
    [
        ("arm-cortex-m", "nvic", "0x25 0x0"),
        ("arm-cortex-a", "gic", "0x0 0x25 0x4"),
        ("riscv", "plic", "0x25"),
        ("xtensa", "intc", "0x25"),
    ],
)
def test_interrupts(arch, controller, specifier):
    dts = _dts(arch, irq=37)
    assert f"interrupts = <{specifier}>;" in dts
    assert f"interrupt-parent = <&{controller}>;" in dts
    assert f"{controller}: {controller} {{" in dts
    cells = int(re.search(r"#interrupt-cells = <(\w+)>", dts)[1], 16)
    assert len(specifier.split()) == cells


def test_a_complete_specifier_is_kept():
    assert "interrupts = <0x1 0xd 0x8>;" in _dts("arm-cortex-a", irq=[1, 13, 8])


def test_no_irq_no_interrupts():
    assert "interrupts =" not in _dts("arm-cortex-m")
