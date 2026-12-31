"""A model that lists its own ``id`` field must still get a primary key."""

import ast

import pytest
from eostudio.codegen.webapp import WebAppGenerator


def _columns(backend, fields):
    """Map each class attribute of the generated model to the source of every value assigned to it."""
    files = WebAppGenerator(backend=backend).generate([], "Shop", [{"name": "Order", "fields": fields}])
    path = "backend/models.py" if backend == "flask" else "backend/shop/models.py"
    cls = next(n for n in ast.parse(files[path]).body if isinstance(n, ast.ClassDef))
    columns = {}
    for node in cls.body:
        if isinstance(node, ast.Assign):
            columns.setdefault(node.targets[0].id, []).append(ast.unparse(node.value))
    return columns


def test_flask_id_is_assigned_once_and_is_the_primary_key():
    columns = _columns("flask", [{"name": "id", "type": "int"}, {"name": "title", "type": "str"}])

    assert columns["id"] == ["db.Column(db.Integer, primary_key=True)"]
    assert columns["title"] == ["db.Column(db.String(255))"]


def test_flask_keeps_the_type_of_a_string_id():
    assert _columns("flask", [{"name": "id", "type": "str"}])["id"] == ["db.Column(db.String(255), primary_key=True)"]


def test_django_leaves_an_integer_id_to_the_framework():
    columns = _columns("django", [{"name": "id", "type": "int"}, {"name": "title", "type": "str"}])

    assert "id" not in columns
    assert "title" in columns


def test_django_marks_a_string_id_as_the_primary_key():
    columns = _columns("django", [{"name": "id", "type": "str"}])

    assert columns["id"] == ["models.CharField(max_length=255, primary_key=True)"]


@pytest.mark.parametrize("backend", ["flask", "django"])
def test_model_with_only_an_id_is_valid_python(backend):
    _columns(backend, [{"name": "id", "type": "int"}])
