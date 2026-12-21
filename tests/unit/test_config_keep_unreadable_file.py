"""ConfigManager does not overwrite a settings file it cannot read."""

import json

import pytest

from eostudio.core.ide.config_manager import ConfigManager, ConfigScope


@pytest.fixture()
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    path = tmp_path / ".eostudio" / "settings.json"
    path.parent.mkdir()
    return path


BROKEN = '{"editor.tabSize": 2, "editor.theme": "light",}'


def test_set_keeps_a_broken_file(settings, tmp_path):
    settings.write_text(BROKEN, encoding="utf-8")
    with pytest.raises(ValueError, match="settings.json"):
        ConfigManager(str(tmp_path)).set("editor.fontSize", 16, ConfigScope.WORKSPACE)
    assert settings.read_text(encoding="utf-8") == BROKEN


def test_import_keeps_a_broken_file(settings, tmp_path):
    settings.write_text(BROKEN, encoding="utf-8")
    incoming = tmp_path / "incoming.json"
    incoming.write_text('{"editor.fontSize": 16}', encoding="utf-8")
    with pytest.raises(ValueError, match="settings.json"):
        ConfigManager(str(tmp_path)).import_config(str(incoming), ConfigScope.WORKSPACE)
    assert settings.read_text(encoding="utf-8") == BROKEN


def test_set_still_creates_and_extends_the_file(settings, tmp_path):
    config = ConfigManager(str(tmp_path))
    config.set("editor.fontSize", 16, ConfigScope.WORKSPACE)
    config.set("editor.tabSize", 2, ConfigScope.WORKSPACE)
    assert json.loads(settings.read_text(encoding="utf-8")) == {"editor.fontSize": 16, "editor.tabSize": 2}
