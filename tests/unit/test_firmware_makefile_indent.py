"""The firmware Makefile keeps its rules at column 0 however many sources it lists."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


@pytest.mark.parametrize("target", FirmwareGenerator.SUPPORTED_TARGETS)
def test_rules_start_at_the_margin_and_recipes_with_a_tab(target):
    board = {"name": "board", "peripherals": [{"type": "uart", "name": "uart0"}]}
    makefile = FirmwareGenerator(board, target).generate()["Makefile"]
    lines = makefile.splitlines()
    assert lines[0].startswith("# Makefile")
    for rule in ("all: $(TARGET).elf $(TARGET).bin", "%.o: %.c", "clean:"):
        assert lines[lines.index(rule) + 1].startswith("\t")


@pytest.mark.parametrize("sources", [["main.c"], ["main.c", "a.c"], ["main.c", "a.c", "drivers/b.c"]])
def test_every_source_is_listed(sources):
    makefile = FirmwareGenerator.generate_makefile(sources, ["."])
    value = re.search(r"^SRCS = ((?:.*\\\n)*.*)$", makefile, re.M).group(1)
    assert value.replace("\\\n", " ").split() == sources
