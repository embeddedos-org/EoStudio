"""Relations declared on the schema become foreign keys in the SQL and SQLAlchemy exports."""

from __future__ import annotations

import sqlite3

import pytest

from eostudio.codegen.database import (
    DatabaseColumn,
    DatabaseRelation,
    DatabaseSchema,
    DatabaseTable,
    generate_sql,
    generate_sqlalchemy,
)


def _schema(relation_type="many-to-one", foreign_key=None):
    schema = DatabaseSchema("blog")
    schema.add_table(DatabaseTable("users", [DatabaseColumn("id", "INTEGER", primary_key=True)]))
    author = DatabaseColumn("author_id", "INTEGER", foreign_key=foreign_key)
    schema.add_table(DatabaseTable("posts", [DatabaseColumn("id", "INTEGER", primary_key=True), author]))
    schema.add_relation(DatabaseRelation("posts", "author_id", "users", "id", relation_type))
    return schema


@pytest.mark.parametrize("relation_type", ["many-to-one", "one-to-one"])
def test_sqlite_enforces_the_relation(relation_type):
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(generate_sql(_schema(relation_type)))
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("INSERT INTO users (id) VALUES (1)")
        conn.execute("INSERT INTO posts (author_id) VALUES (1)")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO posts (author_id) VALUES (99)")
    finally:
        conn.close()


def test_sqlalchemy_column_has_the_key_its_relationship_needs():
    source = generate_sqlalchemy(_schema())
    assert 'author_id = Column(Integer, ForeignKey("users.id"))' in source
    assert 'users = relationship("Users")' in source


def test_key_declared_twice_is_written_once():
    assert generate_sql(_schema(foreign_key="users.id")).count("FOREIGN KEY") == 1


def test_many_to_many_is_not_a_column_key():
    assert "FOREIGN KEY" not in generate_sql(_schema("many-to-many"))
