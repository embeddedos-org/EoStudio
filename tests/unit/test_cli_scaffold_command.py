"""``EoStudio scaffold`` drives the real Scaffolder; only its post-create step is off."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.scaffold import Scaffolder, TemplateRegistry


@pytest.fixture(autouse=True)
def no_post_scaffold(monkeypatch):
    """Skip ``git init`` and package installs."""
    monkeypatch.setattr(Scaffolder, "post_scaffold", staticmethod(lambda output_dir, config: None))


def test_list_names_every_template():
    result = CliRunner().invoke(cli, ["scaffold", "--list"])

    assert result.exit_code == 0, result.exception
    assert all(t.name in result.output for t in TemplateRegistry().list())


@pytest.mark.parametrize(("extra", "directory"), [(["--name", "demo"], "demo"), ([], "cli-click")])
def test_template_is_created(tmp_path, extra, directory):
    result = CliRunner().invoke(cli, ["scaffold", "cli-click", "-o", str(tmp_path), *extra])

    assert result.exit_code == 0, result.exception
    assert f"Scaffolded '{directory}'" in result.output
    template = TemplateRegistry().get("cli-click")
    assert template is not None
    created = [p for p in (tmp_path / directory).rglob("*") if p.is_file()]
    assert len(created) == len(template.files)
    assert (tmp_path / directory / "pyproject.toml").is_file()


def test_unknown_template_is_an_error_message(tmp_path):
    result = CliRunner().invoke(cli, ["scaffold", "nope", "-o", str(tmp_path)])

    assert result.exit_code == 1
    assert "unknown template 'nope'" in result.output
