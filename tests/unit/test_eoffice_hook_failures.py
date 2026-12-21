"""eOffice hooks report whether the backend accepted the request."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import requests

from eostudio.plugins import eoffice_plugin
from eostudio.plugins.plugin_base import PluginHook

HOOKS = [
    (PluginHook.ON_EXPORT, {"code": "int x;", "filename": "a.c"}, "documentation_created"),
    (PluginHook.ON_SIMULATE, {"metrics": {"ram": 1}}, "sheet_created"),
    (PluginHook.ON_ERROR, {"message": "boom"}, "error_logged"),
]


@pytest.fixture
def plugin(monkeypatch):
    """A plugin whose backend answered the health check at activation."""
    healthy = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"version": "1"})
    monkeypatch.setattr(eoffice_plugin.requests, "get", lambda *args, **kwargs: healthy)
    plugin = eoffice_plugin.EOfficePlugin()
    plugin.activate({})
    return plugin


@pytest.mark.parametrize(("hook", "data", "flag"), HOOKS)
def test_failed_request_is_reported(plugin, monkeypatch, hook, data, flag):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("backend is down")

    monkeypatch.setattr(eoffice_plugin.requests, "post", refuse)

    assert plugin.on_hook(hook, data) == {"error": "backend is down"}


@pytest.mark.parametrize(("hook", "data", "flag"), HOOKS)
def test_accepted_request_still_reports_success(plugin, monkeypatch, hook, data, flag):
    accepted = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"id": "1"})
    monkeypatch.setattr(eoffice_plugin.requests, "post", lambda *args, **kwargs: accepted)

    assert plugin.on_hook(hook, data)[flag] is True
