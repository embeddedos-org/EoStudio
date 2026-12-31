"""``EoStudio security`` drives the real SecurityScanner."""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "app.py").write_text("import os\nos.system(cmd)\n", encoding="utf-8")
    return root


def test_findings_are_listed_and_fail_the_command(project):
    result = CliRunner().invoke(cli, ["security", str(project), "--scan", "code"])

    assert result.exit_code == 1, result.exception
    assert "Scan complete" in result.output
    assert "app.py:2" in result.output


def test_clean_project_exits_zero(tmp_path):
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")

    result = CliRunner().invoke(cli, ["security", str(tmp_path)])

    assert result.exit_code == 0, result.exception
    assert "0 issues found" in result.output


def test_json_report(project, tmp_path):
    printed = CliRunner().invoke(cli, ["security", str(project), "--scan", "code", "--format", "json"])
    report = tmp_path / "report.json"
    CliRunner().invoke(cli, ["security", str(project), "--scan", "code", "--format", "json", "-o", str(report)])

    assert json.loads(printed.output)["vulnerabilities"]
    assert json.loads(report.read_text(encoding="utf-8"))["vulnerabilities"]


def test_sarif_is_refused_instead_of_mislabelled(project):
    result = CliRunner().invoke(cli, ["security", str(project), "--format", "sarif"])

    assert result.exit_code == 1
    assert "SARIF reports are not implemented" in result.output
