"""The generated Flask app must connect its models to the application."""

import sys
import types

import pytest

from eostudio.codegen.webapp import WebAppGenerator

MODELS = [{"name": "Order", "fields": [{"name": "title", "type": "str"}]}]


class FakeFlask:
    def __init__(self, name):
        self.config = types.SimpleNamespace(from_object=lambda path: setattr(self, "configured", path))
        self.blueprints = []

    def register_blueprint(self, blueprint, url_prefix):
        self.blueprints.append(blueprint)

    def route(self, path):
        return lambda handler: handler


class FakeSQLAlchemy:
    Model = object
    Integer = "integer"

    def __init__(self):
        self.apps = []

    def init_app(self, app):
        self.apps.append((app, getattr(app, "configured", None)))

    def String(self, size):
        return size

    def Column(self, *args, **kwargs):
        return args


@pytest.mark.parametrize("models", [MODELS, []])
def test_create_app_registers_the_database_after_loading_the_config(monkeypatch, models):
    files = WebAppGenerator(backend="flask").generate([], "Shop", models)
    monkeypatch.setitem(sys.modules, "flask", types.SimpleNamespace(Flask=FakeFlask))
    monkeypatch.setitem(sys.modules, "flask_cors", types.SimpleNamespace(CORS=lambda app, origins: None))
    monkeypatch.setitem(sys.modules, "flask_sqlalchemy", types.SimpleNamespace(SQLAlchemy=FakeSQLAlchemy))
    monkeypatch.setitem(sys.modules, "routes", types.SimpleNamespace(bp="api"))
    generated_models = types.ModuleType("models")
    exec(files["backend/models.py"], generated_models.__dict__)
    monkeypatch.setitem(sys.modules, "models", generated_models)
    namespace = {"__name__": "app"}
    exec(files["backend/app.py"], namespace)

    app = namespace["create_app"]()

    assert generated_models.db.apps == [(app, "config.Config")]
