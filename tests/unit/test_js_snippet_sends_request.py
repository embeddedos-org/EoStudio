"""Generated JavaScript must send the body and query of the request."""

from __future__ import annotations

import json
import re

import pytest

from eostudio.core.devtools.api_client import APIClient, APIRequest, HTTPMethod


def _code(language: str = "javascript", **kwargs) -> str:
    req = APIRequest(method=HTTPMethod.POST, url="https://api.test/users", **kwargs)
    return APIClient().generate_code(req, language)


@pytest.mark.parametrize("language", ["javascript", "typescript"])
def test_object_body_is_sent_as_json(language):
    body = {"name": "Ada", "tags": ["a", None, True]}
    code = _code(language, body=body)

    match = re.search(r'"body": JSON\.stringify\((.*)\)$', code, re.MULTILINE)
    assert match
    assert json.loads(match.group(1)) == body
    assert '"Content-Type": "application/json"' in code


def test_text_body_is_sent_unchanged():
    code = _code(body='say "hi"')
    match = re.search(r'"body": (".*")$', code, re.MULTILINE)
    assert match
    assert json.loads(match.group(1)) == 'say "hi"'


def test_query_parameters_are_in_the_url():
    assert 'fetch("https://api.test/users?q=a+b&page=2", {' in _code(params={"q": "a b", "page": "2"})


def test_request_without_body():
    code = _code(headers={"Accept": "text/plain"})
    options = code.split(", ", 1)[1].split(");", 1)[0]
    assert json.loads(options) == {"method": "POST", "headers": {"Accept": "text/plain"}}
