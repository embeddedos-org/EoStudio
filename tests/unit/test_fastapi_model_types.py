"""The generated FastAPI models module must import for every model field type."""

import datetime
import sys
import types

import pytest
from eostudio.codegen.webapp import WebAppGenerator


def _run_models(monkeypatch, fields):
    """Execute the generated models.py against a stand-in for pydantic."""
    pydantic = types.ModuleType("pydantic")
    pydantic.BaseModel = type("BaseModel", (), {})
    monkeypatch.setitem(sys.modules, "pydantic", pydantic)
    files = WebAppGenerator(backend="fastapi").generate([], "Shop", [{"name": "Order", "fields": fields}])
    namespace = {"__name__": "models"}
    exec(compile(files["backend/app/models.py"], "models.py", "exec"), namespace)
    return namespace["Order"].__annotations__


@pytest.mark.parametrize(
    "ftype,expected",
    [
        ("str", str),
        ("int", int),
        ("float", float),
        ("bool", bool),
        ("date", datetime.date),
        ("datetime", datetime.datetime),
        ("text", str),
        ("list[int]", list[int]),
    ],
)
def test_field_type_resolves(monkeypatch, ftype, expected):
    assert _run_models(monkeypatch, [{"name": "value", "type": ftype}]) == {"value": expected}


def test_date_and_datetime_together(monkeypatch):
    fields = [{"name": "due", "type": "date"}, {"name": "placed_at", "type": "datetime"}]

    assert _run_models(monkeypatch, fields) == {"due": datetime.date, "placed_at": datetime.datetime}


def test_plain_models_do_not_import_datetime():
    models = [{"name": "Order", "fields": [{"name": "title", "type": "str"}]}]
    source = WebAppGenerator(backend="fastapi").generate([], "Shop", models)["backend/app/models.py"]

    assert source.startswith("from pydantic import BaseModel\n")
