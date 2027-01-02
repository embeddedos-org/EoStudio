"""The generated API client must not parse the body of a 204 response."""

import pytest

from eostudio.codegen.webapp import WebAppGenerator

MODELS = [{"name": "Order", "fields": [{"name": "title", "type": "str"}]}]


@pytest.mark.parametrize("backend", ["fastapi", "flask", "express"])
def test_client_returns_before_parsing_an_empty_response(backend):
    files = WebAppGenerator("react", backend).generate([], "Shop", MODELS)
    client = files["frontend/src/api/client.ts"]

    assert any("204" in text for path, text in files.items() if path.startswith("backend/"))
    guard = client.index("if (response.status === 204) {\n    return undefined as T;\n  }")
    assert client.index("if (!response.ok)") < guard < client.index("return response.json();")
