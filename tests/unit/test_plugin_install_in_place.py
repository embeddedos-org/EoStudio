"""PluginManager.install_from_path() keeps the source plugin intact."""

from __future__ import annotations

import json

from eostudio.plugins.plugin_base import PluginManager


def _write_plugin(directory, source):
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(json.dumps({"id": "demo", "name": "Demo"}), encoding="utf-8")
    (directory / "demo.py").write_text(source, encoding="utf-8")


def test_installing_a_plugin_that_is_already_in_place_keeps_it(tmp_path):
    plugin = tmp_path / "plugins" / "demo"
    _write_plugin(plugin, "x = 1\n")
    manager = PluginManager([str(tmp_path / "plugins")])

    assert manager.install_from_path(str(plugin)).id == "demo"

    assert (plugin / "demo.py").read_text(encoding="utf-8") == "x = 1\n"
    assert [m.id for m in manager.list_plugins()] == ["demo"]


def test_installing_from_elsewhere_still_replaces_the_old_copy(tmp_path):
    installed = tmp_path / "plugins" / "demo"
    _write_plugin(installed, "old\n")
    _write_plugin(tmp_path / "src", "new\n")

    PluginManager([str(tmp_path / "plugins")]).install_from_path(str(tmp_path / "src"))

    assert (installed / "demo.py").read_text(encoding="utf-8") == "new\n"
