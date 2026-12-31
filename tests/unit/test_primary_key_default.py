"""A primary key keeps its default in the generated SQL."""

from __future__ import annotations

import sqlite3

import pytest

from eostudio.codegen.database import DatabaseColumn, DatabaseSchema, DatabaseTable, generate_sql


def _sql(dialect, type_str="UUID", default=None):
    columns = [DatabaseColumn("id", type_str, primary_key=True, default=default), DatabaseColumn("name")]
    return generate_sql(DatabaseSchema("app", [DatabaseTable("sessions", columns)]), dialect)


def test_sqlite_generates_the_key():
    db = sqlite3.connect(":memory:")
    db.executescript(_sql("sqlite", default="(lower(hex(randomblob(16))))"))
    db.executemany("INSERT INTO sessions (name) VALUES (?)", [("a",), ("b",)])
    keys = [key for (key,) in db.execute("SELECT id FROM sessions")]
    assert len(set(keys)) == 2
    assert all(len(key) == 32 for key in keys)


@pytest.mark.parametrize("dialect", ["postgresql", "mysql"])
def test_default_is_written(dialect):
    assert "PRIMARY KEY DEFAULT (uuid())" in _sql(dialect, default="(uuid())")


@pytest.mark.parametrize("dialect", ["sqlite", "postgresql", "mysql"])
def test_keys_without_default_are_unchanged(dialect):
    assert "DEFAULT" not in _sql(dialect)
    assert "DEFAULT" not in _sql(dialect, "SERIAL")
