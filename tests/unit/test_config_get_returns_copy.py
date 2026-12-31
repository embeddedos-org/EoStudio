"""ConfigManager.get() returns a value the caller may edit."""

import pytest

from eostudio.core.ide.config_manager import ConfigManager, ConfigScope, ConfigSchema


@pytest.fixture()
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    manager = ConfigManager(str(tmp_path))
    # Not a built-in key, so a failing run cannot change defaults other tests see.
    manager.register_schema(ConfigSchema("demo.exclude", dict, {"a": True}))
    return manager


def test_editing_the_result_does_not_change_the_default(config):
    config.get("demo.exclude")["b"] = True
    assert config.get("demo.exclude") == {"a": True}


def test_listener_is_called_after_read_edit_set(config):
    seen = []
    config.on_change("demo.exclude", lambda key, value: seen.append(value))
    for name in ("b", "c"):
        value = config.get("demo.exclude")
        value[name] = True
        config.set("demo.exclude", value, ConfigScope.WORKSPACE)
    assert seen == [{"a": True, "b": True}, {"a": True, "b": True, "c": True}]
