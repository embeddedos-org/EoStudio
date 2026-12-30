"""Plugins with the same module name each run their own code."""

from __future__ import annotations

import json
import sys

import pytest

from eostudio.plugins.plugin_base import PluginManager


def write_plugin(directory, plugin_id, module, body=""):
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(json.dumps({"id": plugin_id, "name": plugin_id, "entry_point": module}))
    source = f"from eostudio.plugins.plugin_base import Plugin\n\n\nclass MyPlugin(Plugin):\n    owner = {plugin_id!r}\n"
    (directory / f"{module}.py").write_text(source + body)


@pytest.fixture
def clean_imports(monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    yield
    for name in [n for n in sys.modules if n.partition(".")[0] == "shared_entry"]:
        del sys.modules[name]


def _owners(tmp_path):
    manager = PluginManager([str(tmp_path)])
    manager.discover()
    for plugin_id in ("first", "second"):
        assert manager.load(plugin_id) is True
    return [manager.get_plugin(plugin_id).owner for plugin_id in ("first", "second")]


def test_modules_with_the_same_name(tmp_path, clean_imports):
    for plugin_id in ("first", "second"):
        write_plugin(tmp_path / plugin_id, plugin_id, "shared_entry")

    assert _owners(tmp_path) == ["first", "second"]


def test_packages_with_the_same_name(tmp_path, clean_imports):
    for plugin_id in ("first", "second"):
        write_plugin(tmp_path / plugin_id, plugin_id, "main")
        package = tmp_path / plugin_id / "shared_entry"
        package.mkdir()
        (package / "__init__.py").write_text("")
        (tmp_path / plugin_id / "main.py").rename(package / "main.py")
        manifest = {"id": plugin_id, "name": plugin_id, "entry_point": "shared_entry.main"}
        (tmp_path / plugin_id / "manifest.json").write_text(json.dumps(manifest))

    assert _owners(tmp_path) == ["first", "second"]
