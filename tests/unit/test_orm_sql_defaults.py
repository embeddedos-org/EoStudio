"""SQL column defaults become valid defaults in the ORM exports."""

from __future__ import annotations

import ast
import builtins

import pytest

from eostudio.codegen.database import (
    DatabaseColumn,
    DatabaseSchema,
    DatabaseTable,
    generate_django_models,
    generate_prisma,
    generate_sqlalchemy,
)


def _schema(default, type_str):
    columns = [DatabaseColumn("id", "INTEGER", primary_key=True), DatabaseColumn("value", type_str, default=default)]
    return DatabaseSchema("iot", [DatabaseTable("sensors", columns)])


def _line(source):
    return next(line.strip() for line in source.splitlines() if line.strip().startswith("value "))


def _undefined_names(source):
    tree = ast.parse(source)
    known = set(dir(builtins))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            known |= {alias.name for alias in node.names}
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            known.add(node.name)
        elif isinstance(node, ast.arg):
            known.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            known.add(node.id)
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - known


CASES = [
    ("'active'", "VARCHAR", "'active'", "'active'", '"active"'),
    ("'it''s'", "TEXT", '"it\'s"', '"it\'s"', '"it\'s"'),
    ("FALSE", "BOOLEAN", "False", "False", "false"),
    ("true", "BOOLEAN", "True", "True", "true"),
    ("CURRENT_TIMESTAMP", "TIMESTAMP", "func.now()", "timezone.now", "now()"),
    ("0", "INTEGER", "0", "0", "0"),
]


@pytest.mark.parametrize("default,type_str,sqlalchemy,django,prisma", CASES)
def test_default_is_translated(default, type_str, sqlalchemy, django, prisma):
    schema = _schema(default, type_str)
    assert _line(generate_sqlalchemy(schema)).endswith(f"default={sqlalchemy})")
    assert _line(generate_django_models(schema)).endswith(f"default={django})")
    assert _line(generate_prisma(schema)).endswith(f"@default({prisma})")


@pytest.mark.parametrize("generate", [generate_sqlalchemy, generate_django_models])
@pytest.mark.parametrize("default,type_str", [case[:2] for case in CASES] + [("NULL", "TEXT"), ("'{}'", "JSON")])
def test_python_models_compile_and_use_known_names(generate, default, type_str):
    source = generate(_schema(default, type_str))
    compile(source, "models.py", "exec")
    assert _undefined_names(source) == set()


def test_prisma_writes_no_null_default():
    assert _line(generate_prisma(_schema("NULL", "TEXT"))) == "value String?"


def test_django_keeps_the_built_in_default_when_the_column_has_none():
    assert _line(generate_django_models(_schema(None, "BOOLEAN"))).startswith(
        "value = models.BooleanField(default=False,"
    )
