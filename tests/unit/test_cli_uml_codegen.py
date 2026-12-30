"""``EoStudio uml-codegen`` writes the code that UMLCodeGen returns."""

from __future__ import annotations

import ast
import json

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli


def _run(tmp_path, diagram, *args):
    path = tmp_path / "shop.json"
    path.write_text(diagram if isinstance(diagram, str) else json.dumps(diagram), encoding="utf-8")
    return CliRunner().invoke(cli, ["uml-codegen", str(path), "-o", str(tmp_path / "out"), *args])


SHOP = {"name": "Shop", "classes": [{"name": "Order", "attributes": ["+id: int"]}, {"name": "Item", "methods": ["+price()"]}]}


def test_python_is_the_default(tmp_path):
    result = _run(tmp_path, SHOP)

    assert result.exit_code == 0, result.exception
    tree = ast.parse((tmp_path / "out" / "shop.py").read_text(encoding="utf-8"))
    assert [n.name for n in tree.body if isinstance(n, ast.ClassDef)] == ["Order", "Item"]


@pytest.mark.parametrize(
    ("language", "files"),
    [
        ("java", ["Item.java", "Order.java"]),
        ("kotlin", ["shop.kt"]),
        ("typescript", ["shop.ts"]),
        ("cpp", ["shop.hpp"]),
        ("csharp", ["shop.cs"]),
    ],
)
def test_every_language_writes_its_files(tmp_path, language, files):
    result = _run(tmp_path, SHOP, "--language", language)

    assert result.exit_code == 0, result.exception
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == files
    text = "".join(p.read_text(encoding="utf-8") for p in (tmp_path / "out").iterdir())
    assert "class Order" in text and "class Item" in text


@pytest.mark.parametrize(("diagram", "message"), [("not json", "not valid JSON"), ({"name": "x"}, "has no classes")])
def test_unusable_input_is_reported(tmp_path, diagram, message):
    result = _run(tmp_path, diagram)

    assert result.exit_code == 1
    assert message in result.output
