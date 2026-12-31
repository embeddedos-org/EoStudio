"""generate_sql() quotes names that are reserved words or not plain identifiers."""

from __future__ import annotations

import sqlite3

import pytest

from eostudio.codegen.database import DatabaseColumn, DatabaseSchema, DatabaseTable, generate_sql


def _schema():
    order = DatabaseTable("order", [DatabaseColumn("id", "INTEGER", primary_key=True), DatabaseColumn("group", "TEXT")])
    order.indexes = [["group"]]
    line = DatabaseTable(
        "order line",
        [
            DatabaseColumn("id", "INTEGER", primary_key=True),
            DatabaseColumn("order_id", "INTEGER", foreign_key="order.id"),
        ],
    )
    return DatabaseSchema("shop", [order, line])


def test_sqlite_accepts_reserved_and_spaced_names():
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(generate_sql(_schema()))
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert {"order", "order line"} <= tables
        assert [r[1] for r in conn.execute('PRAGMA table_info("order")')] == ["id", "group"]
        assert conn.execute('PRAGMA foreign_key_list("order line")').fetchone()[2:5] == ("order", "order_id", "id")
        assert conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'").fetchall() == [("idx_order_group",)]
    finally:
        conn.close()


@pytest.mark.parametrize("dialect,quoted", [("sqlite", '"order"'), ("postgresql", '"order"'), ("mysql", "`order`")])
def test_each_dialect_uses_its_own_quotes(dialect, quoted):
    sql = generate_sql(_schema(), dialect=dialect)
    assert f"CREATE TABLE {quoted} (" in sql
    assert f"REFERENCES {quoted}(id)" in sql


def test_ordinary_names_are_not_quoted_and_the_schema_is_not_changed():
    schema = DatabaseSchema("shop", [DatabaseTable("items", [DatabaseColumn("id", "INTEGER", primary_key=True)])])
    before = schema.to_dict()
    sql = generate_sql(schema)
    assert "CREATE TABLE items (" in sql
    assert '"' not in sql
    assert schema.to_dict() == before
