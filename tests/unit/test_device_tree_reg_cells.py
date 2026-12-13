"""DeviceTreeGenerator writes each ``reg`` entry with the parent's cell counts.

A ``reg`` property is a list of (address, size) pairs, each address taking the
parent's ``#address-cells`` 32-bit cells and each size its ``#size-cells``
cells. The Cortex-A and RISC-V templates use 2 and 2, and ``/cpus`` uses 1 and
0, so a fixed ``<base size>`` pair is the wrong length there.
"""

import re

import pytest

from eostudio.codegen.device_tree import DeviceTreeGenerator, DeviceTreeNode


def _dts(arch, memory_base, memory_size, uart_base):
    config = {
        "name": "test-board",
        "arch": arch,
        "memory": [{"name": "dram", "base": memory_base, "size": memory_size}],
        "peripherals": [{"type": "uart", "name": "uart0", "base": uart_base, "size": 0x100}],
    }
    return DeviceTreeGenerator.to_dts(DeviceTreeGenerator.from_board_config(config))


def _reg(dts, node_name):
    """The reg cells of the node whose header line is ``[label: ]<node_name> {``."""
    match = re.search(r"^\s*(?:\w+: )?" + re.escape(node_name) + r" \{\n(?:[^{}]*?\n)??\s*reg = <([^>]*)>;", dts, re.M)
    assert match, f"no reg found for {node_name}"
    return match.group(1).split()


@pytest.mark.parametrize("arch", ["arm-cortex-a", "riscv"])
def test_two_cell_layouts_write_two_cell_addresses_and_sizes(arch):
    dts = _dts(arch, 0x80000000, 0x40000000, 0x10000000)
    assert _reg(dts, "memory@80000000") == ["0x0", "0x80000000", "0x0", "0x40000000"]
    assert _reg(dts, "uart0@10000000") == ["0x0", "0x10000000", "0x0", "0x100"]


@pytest.mark.parametrize("arch", ["arm-cortex-a", "riscv"])
def test_two_cell_layouts_keep_the_high_word_of_a_64_bit_address(arch):
    dts = _dts(arch, 0x8_8000_0000, 0x1_0000_0000, 0x10000000)
    assert _reg(dts, "memory@880000000") == ["0x8", "0x80000000", "0x1", "0x0"]


@pytest.mark.parametrize("arch", ["arm-cortex-m", "arm-cortex-a", "riscv", "xtensa"])
def test_cpu_reg_has_no_size_cell(arch):
    # /cpus sets #address-cells = <1> and #size-cells = <0>.
    dts = _dts(arch, 0x20000000, 0x20000, 0x40000000)
    assert _reg(dts, "cpu@0") == ["0x0"]


@pytest.mark.parametrize("arch", ["arm-cortex-m", "xtensa"])
def test_one_cell_layouts_are_unchanged(arch):
    dts = _dts(arch, 0x20000000, 0x20000, 0x40011000)
    assert _reg(dts, "memory@20000000") == ["0x20000000", "0x20000"]
    assert _reg(dts, "uart0@40011000") == ["0x40011000", "0x100"]


def test_parent_without_cell_properties_uses_the_specification_defaults():
    # With no #address-cells/#size-cells on the parent, the Devicetree
    # Specification (and dtc) read reg as 2 address cells and 1 size cell.
    root = DeviceTreeNode(name="/")
    root.add_child(DeviceTreeNode(name="sram@20000000", reg=[(0x20000000, 0x1000)]))
    dts = DeviceTreeGenerator.to_dts(root)
    assert _reg(dts, "sram@20000000") == ["0x0", "0x20000000", "0x1000"]


def test_several_reg_entries_each_get_the_parent_cell_counts():
    root = DeviceTreeNode(name="/", properties={"#address-cells": 2, "#size-cells": 2})
    root.add_child(DeviceTreeNode(name="memory@80000000", reg=[(0x80000000, 0x1000), (0x90000000, 0x2000)]))
    dts = DeviceTreeGenerator.to_dts(root)
    assert _reg(dts, "memory@80000000") == ["0x0", "0x80000000", "0x0", "0x1000", "0x0", "0x90000000", "0x0", "0x2000"]
