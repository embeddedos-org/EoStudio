"""A model that lists its own ``id`` field must not get two ``id`` columns."""

import re

import pytest

from eostudio.codegen import generate_code
from eostudio.formats.project import EoStudioProject


def _generate(tmp_path, framework, id_type):
    fields = [{"name": "id", "type": id_type}, {"name": "title", "type": "str"}]
    project = EoStudioProject(name="Shop")
    project.add_scene("main", {"models": [{"name": "Item", "fields": fields}]})
    path = tmp_path / "shop.EoStudio"
    project.save(str(path))
    (source,) = generate_code(str(path), framework, str(tmp_path / "out")).values()
    return source


@pytest.mark.parametrize("framework", ["database-sql", "database-sqlalchemy", "database-prisma", "database-django"])
@pytest.mark.parametrize("id_type", ["int", "str"])
def test_id_is_declared_once(tmp_path, framework, id_type):
    source = _generate(tmp_path, framework, id_type)

    assert len(re.findall(r"^\s+id\b", source, re.M)) == 1
    assert len(re.findall(r"^\s+title\b", source, re.M)) == 1


def test_integer_id_stays_auto_incrementing(tmp_path):
    assert "id SERIAL PRIMARY KEY" in _generate(tmp_path, "database-sql", "int")


def test_other_id_types_are_kept(tmp_path):
    assert re.search(r"^\s+id VARCHAR.* PRIMARY KEY", _generate(tmp_path, "database-sql", "str"), re.M)
