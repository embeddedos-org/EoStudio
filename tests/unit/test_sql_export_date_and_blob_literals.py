"""The SQL export must store the same values that the query returned."""

from __future__ import annotations

import datetime
import sqlite3
from decimal import Decimal

import pytest

from eostudio.core.devtools.database_client import DatabaseClient, DatabaseConfig, DatabaseType, QueryResult


def _export(value: object, db_type: DatabaseType = DatabaseType.SQLITE) -> str:
    client = DatabaseClient(DatabaseConfig(db_type=db_type))
    return client.export_results(QueryResult(columns=["value"], rows=[[value]]), "sql")


@pytest.mark.parametrize(
    ("value", "stored"),
    [
        (datetime.date(2024, 1, 15), "2024-01-15"),
        (datetime.datetime(2024, 1, 15, 10, 30), "2024-01-15 10:30:00"),
        (b"\x89PNG\x00'", b"\x89PNG\x00'"),
        (memoryview(b"ab"), b"ab"),
        ("it's", "it's"),
        (7, 7),
        (Decimal("1.5"), 1.5),
        (None, None),
    ],
)
def test_exported_value_is_stored_unchanged(value, stored):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE exported_data (value)")
    db.execute(_export(value))
    assert db.execute("SELECT value FROM exported_data").fetchone()[0] == stored
    db.close()


def test_postgresql_binary_literal():
    assert _export(b"\x89P", DatabaseType.POSTGRESQL).endswith("VALUES ('\\x8950');")
