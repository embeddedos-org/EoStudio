"""The generated Django settings must use DATABASE_URL, which docker-compose.yml and .env.example set."""

import re

from eostudio.codegen.webapp import WebAppGenerator


def _database(files):
    namespace = {"__file__": "settings.py"}
    exec(files["backend/shop/settings.py"], namespace)
    return namespace["DATABASES"]["default"]


def test_compose_database_url_is_used(monkeypatch):
    files = WebAppGenerator(backend="django").generate([], "Shop")
    url = re.search(r"DATABASE_URL=(\S+)", files["docker-compose.yml"]).group(1)
    monkeypatch.setenv("DATABASE_URL", url)

    assert _database(files) == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "shop",
        "USER": "postgres",
        "PASSWORD": "postgres",
        "HOST": "db",
        "PORT": "5432",
    }


def test_escaped_password_and_missing_port(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://shop:p%40ss%2Fword@example.test/orders")

    database = _database(WebAppGenerator(backend="django").generate([], "Shop"))

    assert (database["PASSWORD"], database["HOST"], database["PORT"]) == ("p@ss/word", "example.test", "")


def test_default_is_the_local_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    database = _database(WebAppGenerator(backend="django").generate([], "Shop"))

    assert (database["NAME"], database["HOST"], database["PORT"]) == ("shop", "localhost", "5432")
