"""Tests for the ``--category`` option of ``EoStudio plugin search``."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from eostudio.cli.enhanced_commands import plugin_search
from eostudio.cli.main import cli
from eostudio.plugins.marketplace import BUILTIN_CATALOG, PluginCategory, PluginMarketplace


@pytest.fixture(autouse=True)
def _own_plugin_dir(tmp_path, monkeypatch):
    """Keep the marketplace away from the user's own plugin directory."""
    monkeypatch.setattr(PluginMarketplace, "_default_install_dir", staticmethod(lambda: str(tmp_path / "plugins")))


def _search(*args: str):
    return CliRunner().invoke(cli, ["plugin", "search", *args])


def _ids(category: PluginCategory) -> list:
    return sorted(p.id for p in BUILTIN_CATALOG if p.category is category)


def _shown(output: str) -> list:
    """The ids the command printed, each as often as it was printed."""
    lines = output.replace(" ✓", "").replace(" ⭐", "").splitlines()
    ids = {f"  {p.id}": p.id for p in BUILTIN_CATALOG}
    return sorted(ids[line] for line in lines if line in ids)


@pytest.mark.parametrize("category", list(PluginCategory), ids=lambda c: c.value)
def test_every_category_filters_the_results(category):
    result = _search("--category", category.value)

    assert result.exit_code == 0, result.output
    assert _shown(result.output) == _ids(category)


@pytest.mark.parametrize("text", ["AI", "Hardware", "DevTools"])
def test_case_does_not_matter(text):
    result = _search("--category", text)

    assert result.exit_code == 0, repr(result.exception)
    assert _shown(result.output) == _ids(PluginCategory(text.lower()))


def test_unknown_category_is_a_usage_error_that_names_the_categories():
    result = _search("--category", "themes")

    assert result.exit_code == 2, repr(result.exception)
    assert isinstance(result.exception, SystemExit)
    for category in PluginCategory:
        assert f"'{category.value}'" in result.output


def test_option_lists_exactly_the_marketplace_categories():
    option = next(p for p in plugin_search.params if p.name == "category")

    assert list(getattr(option.type, "choices", [])) == [c.value for c in PluginCategory]


@pytest.mark.parametrize("args", [(), ("--category", ""), ("--category=",)], ids=["not given", "empty", "empty with ="])
def test_without_a_category_every_plugin_is_shown(args):
    result = _search(*args)

    assert result.exit_code == 0, result.output
    assert _shown(result.output) == sorted(p.id for p in BUILTIN_CATALOG)
