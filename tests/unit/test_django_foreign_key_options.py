"""Django foreign key fields keep the column's key, unique and target settings."""

from __future__ import annotations

import ast

import pytest

from eostudio.codegen.database import DatabaseColumn, DatabaseSchema, DatabaseTable, generate_django_models


def _field(**column):
    """Return the field class and its options for one column of a table that refers to others."""
    schema = DatabaseSchema(
        "shop",
        [
            DatabaseTable("users", [DatabaseColumn("id", "SERIAL", primary_key=True)]),
            DatabaseTable(
                "countries",
                [DatabaseColumn("id", "SERIAL", primary_key=True), DatabaseColumn("code", "CHAR", unique=True)],
            ),
            DatabaseTable("profiles", [DatabaseColumn("ref", "INTEGER", **column)]),
        ],
    )
    profiles = ast.parse(generate_django_models(schema)).body[-1]
    call = profiles.body[0].value
    options = {k.arg: k.value.value for k in call.keywords if k.arg not in ("on_delete", "db_column")}
    return call.func.attr, call.args[0].value, options


NULL = {"null": True, "blank": True}


@pytest.mark.parametrize(
    ("column", "expected"),
    [
        ({"foreign_key": "users.id"}, ("ForeignKey", "Users", NULL)),
        ({"foreign_key": "users.id", "nullable": False}, ("ForeignKey", "Users", {})),
        ({"foreign_key": "users.id", "primary_key": True}, ("OneToOneField", "Users", {"primary_key": True})),
        ({"foreign_key": "users.id", "unique": True}, ("OneToOneField", "Users", NULL)),
        ({"foreign_key": "countries.code"}, ("ForeignKey", "Countries", {"to_field": "code", **NULL})),
    ],
)
def test_foreign_key_field(column, expected):
    assert _field(**column) == expected
