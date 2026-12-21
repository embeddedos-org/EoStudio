"""The baremetal project builds its startup file, and the linker script defines what it uses."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


@pytest.fixture()
def files():
    return FirmwareGenerator({"name": "board"}, "baremetal").generate()


@pytest.mark.parametrize("build_file", ["Makefile", "CMakeLists.txt"])
def test_startup_file_is_built(files, build_file):
    assert re.search(r"\bstartup\.s\b", files[build_file])


def test_make_turns_assembly_into_an_object(files):
    # clean removes $(OBJS), so startup.s itself must never be in that list.
    assert "OBJS = $(patsubst %.s,%.o,$(SRCS:.c=.o))" in files["Makefile"]
    assert "%.o: %.s" in files["Makefile"]


def test_linker_script_defines_every_startup_symbol(files):
    used = set(re.findall(r"=(_\w+)", files["startup.s"])) | {"_estack"}
    defined = set(re.findall(r"(\w+) = ", files["linker.ld"]))
    assert {"_sidata", "_sdata", "_edata", "_sbss", "_ebss"} <= used
    assert used <= defined


@pytest.mark.parametrize("target", ["eos", "freertos", "zephyr", "linux"])
def test_other_targets_have_no_startup_file(target):
    files = FirmwareGenerator({"name": "board"}, target).generate()
    assert "startup.s" not in files
    assert "startup.s" not in files["Makefile"]
