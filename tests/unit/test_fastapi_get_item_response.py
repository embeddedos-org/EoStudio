"""The generated FastAPI "get one" route must not answer with data that breaks its response model."""

import asyncio
import sys
import types

import pytest

from eostudio.codegen.webapp import WebAppGenerator

MODELS = [{"name": "Order", "fields": [{"name": "id", "type": "int"}, {"name": "title", "type": "str"}]}]


class HTTPException(Exception):
    def __init__(self, status_code, detail):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class APIRouter:
    def __getattr__(self, method):
        return lambda path, **options: lambda handler: handler


@pytest.fixture
def routes(monkeypatch):
    fastapi = types.SimpleNamespace(APIRouter=APIRouter, HTTPException=HTTPException)
    monkeypatch.setitem(sys.modules, "fastapi", fastapi)
    monkeypatch.setitem(sys.modules, "app", types.ModuleType("app"))
    monkeypatch.setitem(sys.modules, "app.models", types.SimpleNamespace(Order=dict))
    namespace = {}
    exec(WebAppGenerator(backend="fastapi").generate([], "Shop", MODELS)["backend/app/routes.py"], namespace)
    return namespace


def test_get_reports_a_missing_item_like_the_empty_list_does(routes):
    assert asyncio.run(routes["list_orders"]()) == []
    try:
        result = asyncio.run(routes["get_order"](7))
    except HTTPException as exc:
        assert (exc.status_code, exc.detail) == (404, "Order not found")
    else:
        pytest.fail(f"get_order(7) returned {result!r}")


def test_routes_without_models_import_only_what_they_use():
    source = WebAppGenerator(backend="fastapi").generate([], "Shop")["backend/app/routes.py"]

    assert source == "from fastapi import APIRouter\n\nrouter = APIRouter()\n"
