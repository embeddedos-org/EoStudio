"""``EoStudio plugin update`` reports a failed update through its exit status."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.plugins.marketplace import InstallResult, PluginMarketplace


@pytest.fixture(autouse=True)
def _own_plugin_dir(tmp_path, monkeypatch):
    """Keep the marketplace away from the user's own plugin directory."""
    monkeypatch.setattr(PluginMarketplace, "_default_install_dir", staticmethod(lambda: str(tmp_path / "plugins")))


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)  # click before 8.2
    except TypeError:
        return CliRunner()  # click 8.2 and later always keep the two streams apart


def _plugin(*args: str):
    return _runner().invoke(cli, ["plugin", *args])


def _results(monkeypatch, outcomes: dict) -> list:
    """Make ``update()`` answer from *outcomes* (id -> success) and list every id as having an update."""
    tried: list = []

    def update(self, plugin_id):
        tried.append(plugin_id)
        ok = outcomes[plugin_id]
        return InstallResult(success=ok, plugin_id=plugin_id, message="Installed" if ok else "pip install failed")

    monkeypatch.setattr(PluginMarketplace, "update", update)
    monkeypatch.setattr(PluginMarketplace, "check_updates", lambda self: list(outcomes))
    return tried


def test_an_unknown_plugin_fails_the_command():
    result = _plugin("update", "no-such-plugin")

    assert result.exit_code == 1
    assert "Plugin 'no-such-plugin' not found in catalog" in result.stderr
    assert "not found" not in result.stdout


def test_update_and_install_report_an_unknown_plugin_alike():
    update, install = _plugin("update", "no-such-plugin"), _plugin("install", "no-such-plugin")

    assert update.exit_code == install.exit_code == 1
    assert update.stderr == install.stderr


def test_a_failed_update_of_one_plugin_fails_the_command(monkeypatch):
    _results(monkeypatch, {"eostudio-copilot": False})

    result = _plugin("update", "eostudio-copilot")

    assert result.exit_code == 1
    assert result.stderr == "❌ pip install failed\n"
    assert result.stdout == ""


def test_a_successful_update_of_one_plugin_exits_zero(monkeypatch):
    _results(monkeypatch, {"eostudio-copilot": True})

    result = _plugin("update", "eostudio-copilot")

    assert result.exit_code == 0
    assert result.stdout == "✅ Installed\n"
    assert result.stderr == ""


def test_updating_all_fails_when_one_plugin_fails_and_still_tries_the_rest(monkeypatch):
    tried = _results(monkeypatch, {"first": True, "second": False, "third": True})

    result = _plugin("update")

    assert tried == ["first", "second", "third"]
    assert result.exit_code == 1
    assert result.stdout == "  ✅ first: Installed\n  ✅ third: Installed\n"
    assert result.stderr == "  ❌ second: pip install failed\n"


def test_updating_all_exits_zero_when_every_plugin_updates(monkeypatch):
    _results(monkeypatch, {"first": True, "second": True})

    result = _plugin("update")

    assert result.exit_code == 0
    assert result.stdout == "  ✅ first: Installed\n  ✅ second: Installed\n"
    assert result.stderr == ""


def test_nothing_to_update_exits_zero(monkeypatch):
    _results(monkeypatch, {})

    result = _plugin("update")

    assert result.exit_code == 0
    assert result.stdout == "All plugins are up to date.\n"
