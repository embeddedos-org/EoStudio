"""``EoStudio test --file`` on a Go module must keep ``go test -v``.

The Go parser reads the ``--- PASS:`` / ``--- FAIL:`` lines, which ``go test``
prints for passing tests only with ``-v``.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest import mock

from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import testing as devtools_testing


def _go_exec(calls: list):
    """Answer like ``go test`` does, with and without ``-v``."""

    def _exec(self, cmd, timeout=300):
        calls.append(cmd)
        if "-v" in cmd:
            out = (
                "=== RUN   TestAdd\n"
                "--- PASS: TestAdd (0.00s)\n"
                "=== RUN   TestSub\n"
                "--- PASS: TestSub (0.00s)\n"
                "=== RUN   TestDiv\n"
                "    calc_test.go:21: got 3, want 2\n"
                "--- FAIL: TestDiv (0.00s)\n"
                "FAIL\n"
                "FAIL\texample.com/calc/pkg/calc\t0.004s\n"
            )
        else:
            out = (
                "--- FAIL: TestDiv (0.00s)\n"
                "    calc_test.go:21: got 3, want 2\n"
                "FAIL\n"
                "FAIL\texample.com/calc/pkg/calc\t0.004s\n"
            )
        return subprocess.CompletedProcess(cmd, 1, stdout=out, stderr="")

    return _exec


def _go_module(tmp_path: Path) -> Path:
    (tmp_path / "go.mod").write_text("module example.com/calc\n\ngo 1.22\n")
    return tmp_path


def test_run_file_keeps_verbose_flag_and_targets_the_package(tmp_path):
    ws = _go_module(tmp_path)
    calls: list = []
    with mock.patch.object(devtools_testing.TestRunner, "_exec", _go_exec(calls)):
        devtools_testing.TestRunner(str(ws)).run_file("pkg/calc/calc_test.go")

    # run_file builds the package path with pathlib, so the separator is the
    # platform's own (./pkg\calc on Windows); only -v is under test here.
    assert calls == [["go", "test", "-v", f"./{Path('pkg', 'calc')}"]]


def test_run_file_in_module_root(tmp_path):
    ws = _go_module(tmp_path)
    calls: list = []
    with mock.patch.object(devtools_testing.TestRunner, "_exec", _go_exec(calls)):
        devtools_testing.TestRunner(str(ws)).run_file("calc_test.go")

    assert calls == [["go", "test", "-v", "./."]]


def test_cli_file_counts_each_go_test(tmp_path):
    ws = _go_module(tmp_path)
    calls: list = []
    with mock.patch.object(devtools_testing.TestRunner, "_exec", _go_exec(calls)):
        result = CliRunner().invoke(cli, ["test", str(ws), "--file", "pkg/calc/calc_test.go"])

    assert "Test framework: go_test" in result.output
    assert "Passed : 2" in result.output
    assert "Failed : 1" in result.output
    assert result.exit_code == 1, result.output


def test_run_all_is_unchanged(tmp_path):
    ws = _go_module(tmp_path)
    calls: list = []
    with mock.patch.object(devtools_testing.TestRunner, "_exec", _go_exec(calls)):
        suite = devtools_testing.TestRunner(str(ws)).run_all()

    assert calls == [["go", "test", "-v", "./..."]]
    assert (suite.passed, suite.failed) == (2, 1)
