"""``EoStudio api`` drives the real APIClient; only httpx is replaced."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.devtools import api_client


@pytest.fixture
def sent(monkeypatch):
    requests: list[dict] = []

    class FakeClient:
        def __init__(self, timeout):
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return None

        def request(self, **kwargs):
            requests.append(kwargs)
            body = {"ok": True}
            return SimpleNamespace(status_code=201, headers={}, content=b"", text="", json=lambda: body)

    monkeypatch.setattr(api_client, "_get_httpx", lambda: SimpleNamespace(Client=FakeClient))
    return requests


def test_request_is_sent_and_response_printed(sent):
    args = ["api", "--method", "POST", "http://localhost/x", "-d", "{}", "-H", "X-Id: 7"]
    result = CliRunner().invoke(cli, args)

    assert result.exit_code == 0, result.exception
    assert (sent[0]["method"], sent[0]["url"], sent[0]["content"]) == ("POST", "http://localhost/x", "{}")
    assert sent[0]["headers"]["X-Id"] == "7"
    assert "Status : 201" in result.output
    assert '"ok": true' in result.output


def test_auth_option_sends_a_bearer_token(sent):
    result = CliRunner().invoke(cli, ["api", "http://localhost/x", "--auth", "t0ken"])

    assert result.exit_code == 0, result.exception
    assert sent[0]["headers"]["Authorization"] == "Bearer t0ken"
