"""generate_sql() writes a primary key made of several columns once, as a table constraint."""

from __future__ import annotations

import sqlite3

import pytest

from eostudio.codegen.database import (
    DatabaseColumn,
    DatabaseSchema,
    DatabaseTable,
    generate_sql,
)

DIALECTS = ("sqlite", "postgresql", "mysql")


def _blog_schema() -> DatabaseSchema:
    schema = DatabaseSchema("blog")
    schema.add_table(DatabaseTable("posts", [DatabaseColumn("id", "INTEGER", primary_key=True)]))
    schema.add_table(DatabaseTable("tags", [DatabaseColumn("id", "INTEGER", primary_key=True)]))
    schema.add_table(
        DatabaseTable(
            "post_tags",
            [
                DatabaseColumn("post_id", "INTEGER", primary_key=True, foreign_key="posts.id"),
                DatabaseColumn("tag_id", "INTEGER", primary_key=True, foreign_key="tags.id"),
                DatabaseColumn("added_at", "DATETIME", nullable=False),
            ],
        )
    )
    return schema


def _table_ddl(sql: str, table: str) -> str:
    start = sql.index(f"CREATE TABLE {table} (")
    return sql[start : sql.index(");", start) + 2]


def test_schema_with_composite_key_is_valid() -> None:
    assert _blog_schema().validate() == []


def test_sqlite_ddl_runs_and_keys_on_both_columns() -> None:
    sql = generate_sql(_blog_schema(), dialect="sqlite")
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(sql)
        info = conn.execute("PRAGMA table_info(post_tags)").fetchall()
        pk_order = {row[1]: row[5] for row in info}
        assert pk_order == {"post_id": 1, "tag_id": 2, "added_at": 0}
        conn.execute("INSERT INTO post_tags VALUES (1, 1, '2026-01-01')")
        conn.execute("INSERT INTO post_tags VALUES (1, 2, '2026-01-01')")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO post_tags VALUES (1, 1, '2026-01-02')")
    finally:
        conn.close()


@pytest.mark.parametrize("dialect", DIALECTS)
def test_composite_key_written_once_as_table_constraint(dialect: str) -> None:
    ddl = _table_ddl(generate_sql(_blog_schema(), dialect=dialect), "post_tags")
    assert ddl.count("PRIMARY KEY") == 1
    assert "    PRIMARY KEY (post_id, tag_id)," in ddl.splitlines()
    assert "AUTOINCREMENT" not in ddl
    assert "AUTO_INCREMENT" not in ddl
    assert "    added_at" in ddl and "NOT NULL" in ddl


@pytest.mark.parametrize("dialect", DIALECTS)
def test_single_column_key_is_unchanged(dialect: str) -> None:
    sql = generate_sql(_blog_schema(), dialect=dialect)
    posts = _table_ddl(sql, "posts")
    assert posts.count("PRIMARY KEY") == 1
    assert "    PRIMARY KEY (" not in posts
    if dialect == "sqlite":
        assert "id INTEGER PRIMARY KEY AUTOINCREMENT" in posts
