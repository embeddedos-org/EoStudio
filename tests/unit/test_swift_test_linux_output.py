"""The swift test parser must read the output of every platform."""

from __future__ import annotations

import pytest

from eostudio.core.devtools import testing as devtools_testing


@pytest.mark.parametrize(
    "names",
    [
        ("-[CalcTests.CalcTests testAdd]", "-[CalcTests.CalcTests testDivide]", "-[CalcTests.CalcTests testSlow]"),
        ("CalcTests.testAdd", "CalcTests.testDivide", "CalcTests.testSlow"),
    ],
    ids=["macos", "linux"],
)
def test_each_test_has_its_status(names):
    add, divide, slow = names
    output = (
        f"Test Case '{add}' started at 2026-01-10 10:00:00.000\n"
        f"Test Case '{add}' passed (0.001 seconds)\n"
        f"Test Case '{divide}' failed (0.002 seconds)\n"
        f"Test Case '{slow}' skipped (0.000 seconds)\n"
    )

    suite = devtools_testing.TestRunner(".")._parse_swift(output, "", "all")

    assert [(t.name, t.status.value) for t in suite.tests] == [
        (add.strip("-[]"), "passed"),
        (divide.strip("-[]"), "failed"),
        (slow.strip("-[]"), "skipped"),
    ]
    assert (suite.passed, suite.failed, suite.skipped) == (1, 1, 1)
    assert suite.tests[1].duration == 0.002
