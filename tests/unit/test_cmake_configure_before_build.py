"""A CMake project must be configured before "cmake --build"; clean() deletes the build folder."""

from __future__ import annotations

import subprocess
from unittest import mock

from eostudio.core.devtools import build_system
from eostudio.core.devtools.build_system import BuildSystemManager


def test_build_configures_the_folder_that_it_builds(tmp_path):
    (tmp_path / "CMakeLists.txt").write_text("project(demo NONE)\n", encoding="utf-8")
    done = subprocess.CompletedProcess("", 0, stdout="", stderr="")

    with mock.patch.object(build_system.subprocess, "run", return_value=done) as run:
        assert BuildSystemManager(str(tmp_path)).build().success

    steps = [step.split() for step in run.call_args.args[0].split(" && ")]
    assert steps == [["cmake", "-S", ".", "-B", "build"], ["cmake", "--build", "build"]]
