"""run_test() must give each framework the test name in the form it reads."""

from __future__ import annotations

import subprocess
from unittest import mock

import pytest

from eostudio.core.devtools import testing as devtools_testing


@pytest.mark.parametrize(
    ("marker", "name", "tail"),
    [
        ("pom.xml", "CalcTest#testDivide", ["mvn", "test", "-Dtest=CalcTest#testDivide"]),
        ("pytest.ini", "test_divide", ["-k", "test_divide"]),
    ],
)
def test_command_has_the_test_name(tmp_path, marker, name, tail):
    (tmp_path / marker).write_text("", encoding="utf-8")
    done = subprocess.CompletedProcess([], 0, stdout="", stderr="")

    with mock.patch.object(devtools_testing.subprocess, "run", return_value=done) as run:
        devtools_testing.TestRunner(str(tmp_path)).run_test(name)

    cmd = run.call_args.args[0]
    assert cmd[-len(tail) :] == tail
