"""Marketplace plugin metadata is read back from installed.json."""

from __future__ import annotations

from eostudio.plugins.marketplace import PluginCategory, PluginMarketplace


def test_installed_plugins_survive_a_new_marketplace(tmp_path):
    PluginMarketplace(install_dir=str(tmp_path)).install("eostudio-copilot")

    reopened = PluginMarketplace(install_dir=str(tmp_path))

    assert [(p.id, p.category) for p in reopened.list_installed()] == [("eostudio-copilot", PluginCategory.AI)]
    assert reopened.uninstall("eostudio-copilot") is True
