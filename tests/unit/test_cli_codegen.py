"""``EoStudio codegen`` writes the files that generate_code() returns."""

from __future__ import annotations

import json

from click.testing import CliRunner

from eostudio.cli.main import cli


def _project(tmp_path) -> str:
    path = tmp_path / "app.eostudio"
    screens = [{"name": "Home", "components": [{"type": "Button", "label": "OK"}]}]
    path.write_text(json.dumps({"name": "app", "scenes": {"main": {"screens": screens}}, "active_scene": "main"}))
    return str(path)


def test_codegen_writes_the_framework_files(tmp_path):
    out = tmp_path / "out"
    result = CliRunner().invoke(cli, ["codegen", _project(tmp_path), "--framework", "html", "-o", str(out)])

    assert result.exit_code == 0, result.exception
    written = [p for p in out.rglob("*") if p.is_file()]
    assert any(p.suffix == ".html" for p in written)
    assert f"Generated {len(written)} files" in result.output


def test_unknown_framework_lists_the_known_ones(tmp_path):
    result = CliRunner().invoke(cli, ["codegen", _project(tmp_path), "--framework", "cobol", "-o", str(tmp_path / "out")])

    assert result.exit_code == 1
    assert "Unknown framework 'cobol'" in result.output
    assert "flutter" in result.output
    assert not (tmp_path / "out").exists()


def test_file_that_is_not_json_is_reported(tmp_path):
    bad = tmp_path / "bad.eostudio"
    bad.write_text("not json")
    result = CliRunner().invoke(cli, ["codegen", str(bad), "-o", str(tmp_path / "out")])

    assert result.exit_code == 1
    assert "Error:" in result.output
