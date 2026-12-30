"""Every relation of a table becomes its own SQLAlchemy relationship."""

from __future__ import annotations

import ast

from eostudio.codegen.database import (
    DatabaseColumn,
    DatabaseRelation,
    DatabaseSchema,
    DatabaseTable,
    generate_sqlalchemy,
)


def _relationships(*from_columns):
    posts = [DatabaseColumn("id", "INTEGER", primary_key=True)]
    posts += [DatabaseColumn(c, "INTEGER", foreign_key="users.id") for c in from_columns]
    users = [DatabaseColumn("id", "INTEGER", primary_key=True)]
    schema = DatabaseSchema(
        "blog",
        [DatabaseTable("users", users), DatabaseTable("posts", posts)],
        [DatabaseRelation("posts", c, "users", "id") for c in from_columns],
    )
    body = ast.parse(generate_sqlalchemy(schema)).body[-1].body
    names = [node.targets[0].id for node in body]
    assert len(names) == len(set(names)), f"assigned twice: {names}"
    return {
        node.targets[0].id: [ast.unparse(k.value) for k in node.value.keywords]
        for node in body
        if isinstance(node.value, ast.Call) and node.value.func.id == "relationship"
    }


def test_two_relations_to_one_table():
    assert _relationships("author_id", "editor_id") == {"author": ["[author_id]"], "editor": ["[editor_id]"]}


def test_columns_without_id_suffix():
    assert _relationships("author", "editor") == {"author_users": ["[author]"], "editor_users": ["[editor]"]}


def test_single_relation_is_unchanged():
    assert _relationships("author_id") == {"users": []}
