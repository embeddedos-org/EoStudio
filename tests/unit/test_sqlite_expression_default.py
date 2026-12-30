"""Column defaults in the SQLite schema are accepted and used by sqlite3."""

from __future__ import annotations

import sqlite3

import pytest

from eostudio.codegen.database import DatabaseColumn, DatabaseSchema, DatabaseTable, generate_sql


def _sql(default, dialect="sqlite"):
    columns = [DatabaseColumn("id", "INTEGER", primary_key=True), DatabaseColumn("value", "TEXT", default=default)]
    return generate_sql(DatabaseSchema("db", [DatabaseTable("t", columns)]), dialect)


@pytest.mark.parametrize(
    ("default", "stored"),
    [
        ("date('2024-02-03', '+1 day')", "2024-02-04"),
        ("(upper('a'))", "A"),
        ("'f(x)'", "f(x)"),
        ("7", "7"),
        ("NULL", None),
    ],
)
def test_default_is_stored(default, stored):
    db = sqlite3.connect(":memory:")
    db.executescript(_sql(default))
    db.execute("INSERT INTO t (id) VALUES (1)")
    assert db.execute("SELECT value FROM t").fetchone() == (stored,)


@pytest.mark.parametrize("dialect", ["postgresql", "mysql"])
def test_other_dialects_are_unchanged(dialect):
    assert "DEFAULT now()" in _sql("now()", dialect)
