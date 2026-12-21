"""``EoStudio config`` drives the real ConfigManager with a temporary home."""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.ide.config_manager import ConfigManager


@pytest.fixture(autouse=True)
def settings(tmp_path, monkeypatch):
    path = tmp_path / "home" / "settings.json"
    monkeypatch.setattr(ConfigManager, "_user_config_path", staticmethod(lambda: path))
    monkeypatch.chdir(tmp_path)
    return path


def _config(*args):
    return CliRunner().invoke(cli, ["config", *args])


def test_set_list_get_and_reset(settings):
    assert _config("--action", "set", "editor.tabSize", "2").exit_code == 0
    assert _config("--action", "set", "editor.formatOnSave", "true").exit_code == 0
    assert json.loads(settings.read_text(encoding="utf-8")) == {"editor.tabSize": 2, "editor.formatOnSave": True}

    assert "editor.tabSize = 2" in _config("--action", "list").output
    assert "editor.tabSize = 2" in _config("--action", "get", "editor.tabSize").output

    assert _config("--action", "reset").exit_code == 0
    assert "editor.tabSize = 4" in _config("--action", "get", "editor.tabSize").output


def test_wrong_type_is_an_error_message(settings):
    result = _config("--action", "set", "editor.tabSize", "wide")

    assert result.exit_code == 1
    assert "Expected type=int" in result.output
    assert not settings.exists()


def test_workspace_scope_is_the_current_directory(tmp_path, settings):
    result = _config("--action", "set", "editor.theme", "light", "--scope", "workspace")

    assert result.exit_code == 0, result.exception
    stored = json.loads((tmp_path / ".eostudio" / "settings.json").read_text(encoding="utf-8"))
    assert stored == {"editor.theme": "light"}
    assert not settings.exists()
