"""Writes through DatabaseClient.execute() on SQLite must survive disconnect()."""

from __future__ import annotations

from pathlib import Path

import pytest

from eostudio.core.devtools.database_client import DatabaseClient, DatabaseConfig


@pytest.fixture
def config(tmp_path: Path) -> DatabaseConfig:
    config = DatabaseConfig(database=str(tmp_path / "app.db"))
    with DatabaseClient(config) as db:
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    return config


def _names(config: DatabaseConfig) -> list:
    with DatabaseClient(config) as db:
        return [row[0] for row in db.execute("SELECT name FROM users ORDER BY id").rows]


def test_insert_update_and_delete_are_saved(config: DatabaseConfig) -> None:
    with DatabaseClient(config) as db:
        db.execute("INSERT INTO users (name) VALUES (?), (?)", ("ada", "bob"))
    assert _names(config) == ["ada", "bob"]
    with DatabaseClient(config) as db:
        db.execute("UPDATE users SET name = 'eve' WHERE name = 'ada'")
        db.execute("DELETE FROM users WHERE name = 'bob'")
    assert _names(config) == ["eve"]


def test_explicit_transaction_can_be_rolled_back(config: DatabaseConfig) -> None:
    with DatabaseClient(config) as db:
        for query in ("BEGIN", "INSERT INTO users (name) VALUES ('ada')", "ROLLBACK"):
            assert db.execute(query).error == ""
        for query in ("BEGIN", "INSERT INTO users (name) VALUES ('bob')", "COMMIT"):
            assert db.execute(query).error == ""
    assert _names(config) == ["bob"]


@pytest.mark.parametrize("fmt, text", [("csv", "name\nada\nbob\n"), ("json", '[{"name": "ada"}, {"name": "bob"}]')])
def test_import_is_saved_in_one_transaction(config: DatabaseConfig, tmp_path: Path, fmt: str, text: str) -> None:
    source = tmp_path / f"users.{fmt}"
    source.write_text(text)
    with DatabaseClient(config) as db:
        statements: list = []
        db._conn.set_trace_callback(statements.append)
        assert db.import_data("users", str(source), fmt) == 2
        assert [s for s in statements if s.startswith("COMMIT")] == ["COMMIT"]
        assert not db._conn.in_transaction
    assert _names(config) == ["ada", "bob"]
