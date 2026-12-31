"""``EoStudio new`` creates a project from a built-in template."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.formats.project import EoStudioProject
from eostudio.templates.samples import BUILTIN_TEMPLATES


@pytest.mark.parametrize("template", sorted(BUILTIN_TEMPLATES))
def test_every_template_can_be_created(tmp_path, template):
    result = CliRunner().invoke(cli, ["new", "--template", template, "-o", str(tmp_path / "p")])

    assert result.exit_code == 0, result.exception
    assert EoStudioProject.load(str(tmp_path / "p" / f"{template}.eostudio")).name == template


def test_unknown_template_lists_the_known_ones(tmp_path):
    result = CliRunner().invoke(cli, ["new", "--template", "nope", "-o", str(tmp_path / "p")])

    assert result.exit_code == 1
    assert "todo-app" in result.output
    assert not (tmp_path / "p").exists()


def test_existing_files_are_not_overwritten(tmp_path):
    (tmp_path / "README.md").write_text("mine")
    result = CliRunner().invoke(cli, ["new", "-o", str(tmp_path)])

    assert result.exit_code == 1
    assert "is not empty" in result.output
    assert (tmp_path / "README.md").read_text() == "mine"


def test_name_is_the_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["new", "demo"])

    assert result.exit_code == 0, result.exception
    assert (tmp_path / "demo" / "todo-app.eostudio").is_file()


def test_list_names_the_templates():
    result = CliRunner().invoke(cli, ["new", "--list"])

    assert result.exit_code == 0, result.exception
    assert all(name in result.output for name in BUILTIN_TEMPLATES)
