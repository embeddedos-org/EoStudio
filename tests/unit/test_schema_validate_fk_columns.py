"""DatabaseSchema.validate() checks the columns that foreign keys and relations name."""

from __future__ import annotations

from eostudio.codegen.database import DatabaseColumn, DatabaseRelation, DatabaseSchema, DatabaseTable


def _schema(foreign_key=None, relation=None):
    users = DatabaseTable("users", [DatabaseColumn("id", "INTEGER", primary_key=True)])
    orders = DatabaseTable(
        "orders",
        [
            DatabaseColumn("id", "INTEGER", primary_key=True),
            DatabaseColumn("user_id", "INTEGER", foreign_key=foreign_key),
        ],
    )
    return DatabaseSchema("shop", [users, orders], [DatabaseRelation(*relation)] if relation else [])


def test_unknown_foreign_key_column():
    assert _schema("users.uid").validate() == ["Column 'orders.user_id' references unknown column 'users.uid'."]


def test_unknown_relation_columns():
    assert _schema(relation=("orders", "user", "users", "uid")).validate() == [
        "Relation references unknown column 'orders.user'.",
        "Relation references unknown column 'users.uid'.",
    ]


def test_unknown_table_is_reported_once():
    assert _schema("people.id").validate() == ["Column 'orders.user_id' references unknown table 'people'."]
    assert _schema(relation=("orders", "user_id", "people", "id")).validate() == [
        "Relation references unknown table 'people'."
    ]


def test_valid_schema():
    assert _schema("users.id", ("orders", "user_id", "users", "id")).validate() == []
