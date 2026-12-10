"""Tests for the Maven (Surefire) output parser in ``TestRunner``.

Surefire prints a ``Tests run:`` line for each test class, then the totals of
the module. The counts must come from the totals, not from the first class.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import testing as devtools_testing

# One module, two test classes; the second class has a failure and a skip.
# Surefire 2.x / 3.0 class lines end with " - in <class>".
MVN_ONE_MODULE = """\
[INFO] -------------------------------------------------------
[INFO]  T E S T S
[INFO] -------------------------------------------------------
[INFO] Running com.example.AppTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.012 s - in com.example.AppTest
[INFO] Running com.example.CalcTest
[ERROR] Tests run: 3, Failures: 1, Errors: 0, Skipped: 1, Time elapsed: 0.021 s <<< FAILURE! - in com.example.CalcTest
[ERROR] com.example.CalcTest.testDivide  Time elapsed: 0.003 s  <<< FAILURE!
[INFO]
[INFO] Results:
[INFO]
[ERROR] Failures:
[ERROR]   CalcTest.testDivide:15 expected:<2> but was:<3>
[INFO]
[ERROR] Tests run: 5, Failures: 1, Errors: 0, Skipped: 1
[INFO]
[INFO] BUILD FAILURE
"""

# Multi-module reactor build, Surefire 3.x class lines (" -- in <class>").
MVN_TWO_MODULES = """\
[INFO] Building core 1.0
[INFO] Running com.example.core.ParserTest
[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.030 s -- in com.example.core.ParserTest
[INFO] Running com.example.core.LexerTest
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 1, Time elapsed: 0.010 s -- in com.example.core.LexerTest
[INFO] Results:
[INFO] Tests run: 10, Failures: 0, Errors: 0, Skipped: 1
[INFO] Building web 1.0
[INFO] Running com.example.web.RouteTest
[ERROR] Tests run: 3, Failures: 0, Errors: 1, Skipped: 0, Time elapsed: 0.050 s <<< FAILURE! -- in com.example.web.RouteTest
[INFO] Results:
[ERROR] Tests run: 3, Failures: 0, Errors: 1, Skipped: 0
"""


def _counts(stdout: str) -> tuple[int, int, int, int, int]:
    suite = devtools_testing.TestRunner(".")._parse_junit_mvn(stdout, "", "all")
    return suite.total, suite.passed, suite.failed, suite.errors, suite.skipped


def test_counts_come_from_the_module_totals_not_the_first_class():
    # total, passed, failed, errors, skipped
    assert _counts(MVN_ONE_MODULE) == (5, 3, 1, 0, 1)


def test_multi_module_totals_are_added_up():
    assert _counts(MVN_TWO_MODULES) == (13, 11, 0, 1, 1)


def test_class_lines_are_added_up_when_there_is_no_module_total():
    # e.g. output cut off before the "Results:" section
    class_lines_only = "\n".join(line for line in MVN_ONE_MODULE.splitlines() if "Time elapsed: 0.0" in line)
    assert _counts(class_lines_only) == (5, 3, 1, 0, 1)


def test_single_class_output_is_unchanged():
    out = (
        "[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.012 s - in com.example.AppTest\n"
        "[INFO] Results:\n"
        "[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0\n"
    )
    assert _counts(out) == (2, 2, 0, 0, 0)
    assert _counts("[INFO] BUILD SUCCESS\n") == (0, 0, 0, 0, 0)


def test_cli_reports_a_failure_in_a_later_test_class(tmp_path: Path):
    (tmp_path / "pom.xml").write_text("<project/>\n")

    def _exec(self, cmd, timeout=300):
        return subprocess.CompletedProcess(cmd, 1, stdout=MVN_ONE_MODULE, stderr="")

    with mock.patch.object(devtools_testing.TestRunner, "_exec", _exec):
        result = CliRunner().invoke(cli, ["test", str(tmp_path)])

    assert "Test framework: junit" in result.output
    assert "Passed : 3" in result.output
    assert "Failed : 1" in result.output
    assert "Skipped: 1" in result.output
    assert result.exit_code == 1, result.output
