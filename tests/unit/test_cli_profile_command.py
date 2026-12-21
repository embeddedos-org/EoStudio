"""``EoStudio profile`` runs the real Profiler on a small script."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import profiler as profiler_mod


@pytest.fixture(autouse=True)
def python_is_this_interpreter(monkeypatch):
    """Not every OS has a ``python`` on PATH."""
    real_run = subprocess.run

    def run(cmd, **kwargs):
        return real_run([sys.executable, *cmd[1:]] if cmd[0] == "python" else cmd, **kwargs)

    monkeypatch.setattr(profiler_mod.subprocess, "run", run)


@pytest.fixture
def script(tmp_path):
    path = tmp_path / "work.py"
    path.write_text("def work():\n    return [bytearray(1024) for _ in range(2000)]\ndata = work()\n", encoding="utf-8")
    return path


def test_cpu_profile_lists_functions_and_saves_json(script, tmp_path):
    report = tmp_path / "report.json"
    result = CliRunner().invoke(cli, ["profile", str(script), "-o", str(report)])

    assert result.exit_code == 0, result.exception
    assert "Total time" in result.output
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["type"] == "cpu"
    assert "work" in {s["function"] for s in data["samples"]}


def test_memory_profile_reports_peak_and_allocations(script):
    result = CliRunner().invoke(cli, ["profile", str(script), "--type", "memory"])

    assert result.exit_code == 0, result.exception
    assert "Peak memory" in result.output
    assert "work.py:2" in result.output


def test_failing_script_is_an_error(tmp_path):
    broken = tmp_path / "broken.py"
    broken.write_text("raise SystemError\n", encoding="utf-8")

    result = CliRunner().invoke(cli, ["profile", str(broken), "--type", "memory"])

    assert result.exit_code == 1
    assert "no profile data collected" in result.output
