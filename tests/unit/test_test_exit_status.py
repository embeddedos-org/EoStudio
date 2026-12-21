"""A failed test command must never look like a passing run."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import testing as devtools_testing

COLLECTION_ERROR = "ImportError while importing test module\nE   No module named 'tokens'\n1 error in 0.10s\n"
GO_BUILD_FAILED = """\
=== RUN   TestA
--- PASS: TestA (0.00s)
PASS
ok  \tm/a\t0.1s
FAIL\tm/b [build failed]
"""


def _run_all(workspace: Path, code: int, stdout: str) -> devtools_testing.TestSuite:
    done = subprocess.CompletedProcess([], code, stdout, "")
    with mock.patch.object(devtools_testing.TestRunner, "_exec", return_value=done):
        return devtools_testing.TestRunner(str(workspace)).run_all()


@pytest.fixture
def pytest_project(tmp_path: Path) -> Path:
    (tmp_path / "pytest.ini").write_text("[pytest]\n")
    return tmp_path


def test_collection_error_is_an_error(pytest_project: Path) -> None:
    suite = _run_all(pytest_project, 2, COLLECTION_ERROR)
    assert (suite.passed, suite.failed, suite.errors, suite.total) == (0, 0, 1, 1)
    assert suite.tests[0].name == "(exit status 2)"
    assert suite.tests[0].stdout == COLLECTION_ERROR


def test_cli_exits_with_a_failure(pytest_project: Path) -> None:
    done = subprocess.CompletedProcess([], 2, COLLECTION_ERROR, "")
    with mock.patch.object(devtools_testing.TestRunner, "_exec", return_value=done):
        result = CliRunner().invoke(cli, ["test", str(pytest_project)])
    assert result.exit_code == 1
    assert "Passed : 0" in result.output


def test_go_package_that_does_not_build(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module m\n")
    suite = _run_all(tmp_path, 1, GO_BUILD_FAILED)
    assert (suite.passed, suite.errors) == (1, 1)


def test_a_failed_test_already_explains_the_exit_status(pytest_project: Path) -> None:
    suite = _run_all(pytest_project, 1, "test_a.py::test_x FAILED [100%]\n")
    assert (suite.failed, suite.errors, suite.total) == (1, 0, 1)


def test_successful_run_is_unchanged(pytest_project: Path) -> None:
    suite = _run_all(pytest_project, 0, "test_a.py::test_x PASSED [100%]\n")
    assert (suite.passed, suite.errors, suite.total) == (1, 0, 1)
