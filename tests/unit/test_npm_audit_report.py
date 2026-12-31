"""scan_dependencies() must understand the npm audit report of npm 7 and later."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from eostudio.core.devtools import security
from eostudio.core.devtools.security import SecurityScanner, Severity, Vulnerability

URL = "https://github.com/advisories/GHSA-xvch-5gv4-984h"
ADVISORY = {"source": 1, "name": "minimist", "title": "Prototype Pollution in minimist", "url": URL}


def _scan(tmp_path: Path, **entry) -> Vulnerability:
    (tmp_path / "package.json").write_text("{}")
    report = {"auditReportVersion": 2, "vulnerabilities": {"pkg": {"name": "pkg", "severity": "moderate", **entry}}}
    done = subprocess.CompletedProcess([], 1, json.dumps(report), "")
    with mock.patch.object(security.subprocess, "run", return_value=done):
        (vuln,) = SecurityScanner(str(tmp_path)).scan_dependencies().vulnerabilities
    return vuln


@pytest.mark.parametrize("fix", [True, False])
def test_boolean_fix_available(tmp_path: Path, fix: bool) -> None:
    vuln = _scan(tmp_path, via=[ADVISORY], fixAvailable=fix)
    assert vuln.title == "Vulnerable dependency: pkg"
    assert vuln.severity is Severity.MEDIUM
    assert vuln.description == "Prototype Pollution in minimist"
    assert vuln.references == [URL]
    assert vuln.fix_suggestion == "Update dependency"


def test_fix_that_needs_a_major_update(tmp_path: Path) -> None:
    fix = {"name": "mkdirp", "version": "3.0.1", "isSemVerMajor": True}
    vuln = _scan(tmp_path, via=[ADVISORY], fixAvailable=fix)
    assert vuln.fix_suggestion == "Update mkdirp to 3.0.1"


def test_package_affected_through_a_dependency(tmp_path: Path) -> None:
    vuln = _scan(tmp_path, via=["minimist"], fixAvailable=True)
    assert vuln.description == "Depends on vulnerable minimist"
    assert vuln.references == []
