"""The Python code from generate_code() must run and send the request's body."""

from __future__ import annotations

import sys
import types
from typing import Any
from unittest import mock

import pytest

from eostudio.core.devtools.api_client import APIClient, APIRequest, HTTPMethod


def _sent(body: Any) -> dict:
    """Run the generated code with a stand-in httpx; return the call's arguments."""
    sent: dict = {}

    def post(url: str, **kwargs: Any) -> mock.Mock:
        sent.update(kwargs)
        return mock.Mock(status_code=200)

    fake = types.ModuleType("httpx")
    fake.post = post  # type: ignore[attr-defined]
    code = APIClient().generate_code(APIRequest(method=HTTPMethod.POST, url="http://api.test/x", body=body))
    with mock.patch.dict(sys.modules, {"httpx": fake}):
        exec(code, {})
    return sent


@pytest.mark.parametrize("body", [{"active": True, "parent": None, "tags": ["a", False]}, [1, None], {"q": "it's \u00e9"}])
def test_json_bodies(body: Any) -> None:
    sent = _sent(body)
    assert sent["json"] == body
    assert "content" not in sent


def test_string_body_is_sent_as_it_is() -> None:
    sent = _sent('{"id": 7}')
    assert sent["content"] == '{"id": 7}'
    assert "json" not in sent


def test_no_body() -> None:
    assert set(_sent(None)) == {"timeout"}
