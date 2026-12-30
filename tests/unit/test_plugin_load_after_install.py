"""A plugin can be loaded right after it was installed."""

from __future__ import annotations

import json
import sys

from eostudio.plugins.plugin_base import PluginManager


def write_plugin(directory, plugin_id, module, body=""):
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(json.dumps({"id": plugin_id, "name": plugin_id, "entry_point": module}))
    source = f"from eostudio.plugins.plugin_base import Plugin\n\n\nclass MyPlugin(Plugin):\n    owner = {plugin_id!r}\n"
    (directory / f"{module}.py").write_text(source + body)


def test_installed_plugin_loads(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    write_plugin(tmp_path / "source", "fresh", "fresh_plugin_module")
    manager = PluginManager([str(tmp_path / "plugins")])
    manager.install_from_path(str(tmp_path / "source"))

    try:
        assert manager.load("fresh") is True
        assert manager.activate("fresh") is True
        assert manager.get_plugin("fresh").owner == "fresh"
        # The installed copy is used, not the directory it came from.
        module = sys.modules["fresh_plugin_module"]
        assert str(tmp_path / "plugins") in module.__file__
    finally:
        sys.modules.pop("fresh_plugin_module", None)
