"""scan_dependencies() must run pip-audit and understand its JSON report."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest import mock

from eostudio.core.devtools import security
from eostudio.core.devtools.security import ScanResult, SecurityScanner

REPORT = {
    "dependencies": [
        {
            "name": "flask",
            "version": "0.5",
            "vulns": [
                {
                    "id": "PYSEC-2019-179",
                    "fix_versions": ["1.0"],
                    "aliases": ["CVE-2019-1010083"],
                    "description": "Denial of service",
                },
                {"id": "PYSEC-0000-1", "fix_versions": [], "aliases": [], "description": "No fix yet"},
            ],
        },
        {"name": "click", "version": "8.1.7", "vulns": []},
        {"name": "local-package", "skip_reason": "Dependency not found on PyPI"},
    ],
    "fixes": [],
}


def _scan(workspace: Path, report: dict, code: int) -> tuple[ScanResult, list[list[str]]]:
    calls: list[list[str]] = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, code, json.dumps(report), "")

    with mock.patch.object(security.subprocess, "run", run):
        return SecurityScanner(str(workspace)).scan_dependencies(), calls


def test_findings_in_requirements(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("flask==0.5\n")
    result, calls = _scan(tmp_path, REPORT, 1)
    assert calls == [["pip-audit", "--format", "json", "-r", "requirements.txt"]]
    first, second = result.vulnerabilities
    assert first.title == "Vulnerable dependency: flask"
    assert first.cwe == "CVE-2019-1010083"
    assert first.fix_suggestion == "Upgrade flask to 1.0"
    assert first.file == "requirements.txt"
    assert second.cwe == "PYSEC-0000-1"
    assert second.fix_suggestion == "Upgrade flask to latest"


def test_project_with_only_a_setup_py(tmp_path: Path) -> None:
    (tmp_path / "setup.py").write_text("")
    result, calls = _scan(tmp_path, REPORT, 1)
    assert calls == [["pip-audit", "--format", "json"]]
    assert [v.file for v in result.vulnerabilities] == ["setup.py", "setup.py"]


def test_no_findings(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("click\n")
    result, _ = _scan(tmp_path, {"dependencies": [{"name": "click", "version": "8.1.7", "vulns": []}]}, 0)
    assert result.vulnerabilities == []
