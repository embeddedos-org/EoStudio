"""run_all_tests.py runs pytest-style tests and reports their failures."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "run_all_tests.py"


@pytest.mark.parametrize(("body", "code"), [("assert False", 1), ("assert True", 0)])
def test_exit_code_follows_a_pytest_function(tmp_path, body, code):
    for name in ("unit", "integration", "functional", "performance", "simulation"):
        (tmp_path / "tests" / name).mkdir(parents=True)
    (tmp_path / "tests" / "unit" / "test_x.py").write_text(f"def test_x():\n    {body}\n", encoding="utf-8")

    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=tmp_path, capture_output=True, text=True)

    assert result.returncode == code, result.stdout + result.stderr
    assert ("ALL COLLECTED TESTS PASSED" in result.stdout) is (code == 0)
    assert "NOT RUN: no tests in tests/performance" in result.stdout
