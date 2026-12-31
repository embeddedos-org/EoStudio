"""SQL types with a length or precision keep their type and size in the ORM exports."""

from __future__ import annotations

import pytest

from eostudio.codegen.database import (
    DatabaseColumn,
    DatabaseSchema,
    DatabaseTable,
    generate_django_models,
    generate_prisma,
    generate_sqlalchemy,
)


@pytest.mark.parametrize(
    "type_str,sqlalchemy,django,prisma",
    [
        ("DECIMAL(12,4)", "Numeric(12, 4)", "DecimalField(max_digits=12, decimal_places=4", "Decimal"),
        ("numeric(8, 2)", "Numeric(8, 2)", "DecimalField(max_digits=8, decimal_places=2", "Decimal"),
        ("DECIMAL(9)", "Numeric(9)", "DecimalField(max_digits=9, decimal_places=0", "Decimal"),
        ("VARCHAR(20)", "String(20)", "CharField(max_length=20", "String"),
        ("INT(11)", "Integer", "IntegerField(", "Int"),
        # Bare and unknown types are mapped as before.
        ("DECIMAL", "Numeric", "DecimalField(max_digits=10, decimal_places=2", "Decimal"),
        ("VARCHAR", "String(255)", "CharField(max_length=255", "String"),
        ("ENUM('a','b')", "String(255)", "CharField(max_length=255", "String"),
    ],
)
def test_sized_type(type_str, sqlalchemy, django, prisma):
    columns = [DatabaseColumn("id", "INTEGER", primary_key=True), DatabaseColumn("value", type_str)]
    schema = DatabaseSchema("shop", [DatabaseTable("items", columns)])
    assert f"    value = Column({sqlalchemy})\n" in generate_sqlalchemy(schema)
    assert f"    value = models.{django}" in generate_django_models(schema)
    assert f"  value {prisma}?\n" in generate_prisma(schema)
