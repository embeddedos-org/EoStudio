"""AITestAgent.run_and_fix_loop() finds the failing files and repairs them."""

from __future__ import annotations

import json
import os
import subprocess
import sys

from eostudio.core.ai.test_agent import AITestAgent


class FakeClient:
    def __init__(self, reply=""):
        self.reply = reply
        self.prompts = []

    def chat(self, messages):
        self.prompts.append(messages[0]["content"])
        return self.reply


def test_failing_pytest_file_is_fixed(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    (tmp_path / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    (tmp_path / "test_sum.py").write_text("def test_sum():\n    assert 1 + 1 == 3\n", encoding="utf-8")
    client = FakeClient("def test_sum():\n    assert 1 + 1 == 2\n")
    report = AITestAgent(client, test_framework="pytest").run_and_fix_loop(str(tmp_path))
    assert report["final_passed"] is True
    assert report["total_attempts"] == 2
    assert [r["file"] for r in report["history"][0]["results"]] == ["test_sum.py"]
    assert len(client.prompts) == 1
    assert "test_sum.py::test_sum" in client.prompts[0]


def _parse(framework, stdout, code=1):
    done = subprocess.CompletedProcess([], code, stdout=stdout, stderr="")
    return AITestAgent(FakeClient(), test_framework=framework)._parse_results(done)


def test_json_report_gives_one_result_per_failing_file():
    suites = [
        {"name": "/p/src/a.test.ts", "status": "passed", "assertionResults": [{"status": "passed"}]},
        {
            "name": "/p/src/b.test.ts",
            "status": "failed",
            "assertionResults": [
                {"status": "passed", "failureMessages": []},
                {"status": "failed", "failureMessages": ["expected 1 to be 2"]},
            ],
        },
        {"name": "/p/src/c.test.ts", "status": "failed", "message": "Cannot find module", "assertionResults": []},
    ]
    results = _parse("vitest", "npm notice\n" + json.dumps({"testResults": suites}))
    assert [(r.file, r.errors) for r in results] == [
        ("/p/src/b.test.ts", ["expected 1 to be 2"]),
        ("/p/src/c.test.ts", ["Cannot find module"]),
    ]
    assert not any(r.passed for r in results)


def test_unreadable_output_still_gives_one_overall_result():
    for framework in ("vitest", "jest", "pytest"):
        (result,) = _parse(framework, "Error: crashed")
        assert (result.file, result.passed, result.errors) == ("all", False, ["Error: crashed"])


def test_passing_run_is_one_overall_result():
    (result,) = _parse("pytest", "1 passed", code=0)
    assert (result.file, result.passed) == ("all", True)
