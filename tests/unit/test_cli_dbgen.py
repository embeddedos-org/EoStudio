"""``EoStudio dbgen`` writes the SQL that generate_sql() returns."""

from __future__ import annotations

import json
import sqlite3

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli

SCHEMA = {
    "name": "shop",
    "tables": [
        {
            "name": "orders",
            "columns": [
                {"name": "id", "type_str": "INTEGER", "primary_key": True},
                {"name": "paid", "type_str": "BOOLEAN"},
            ],
        }
    ],
}
PROJECT = {"name": "p", "scenes": {"db": {"database_schema": SCHEMA}}, "active_scene": "db"}


def _run(tmp_path, data, *args):
    path = tmp_path / "schema.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return CliRunner().invoke(cli, ["dbgen", str(path), *args])


@pytest.mark.parametrize("data", [SCHEMA, PROJECT])
def test_output_file_creates_the_tables(tmp_path, data):
    out = tmp_path / "schema.sql"
    result = _run(tmp_path, data, "-o", str(out))

    assert result.exit_code == 0, result.exception
    assert "Generated 1 tables" in result.output
    con = sqlite3.connect(":memory:")
    con.executescript(out.read_text(encoding="utf-8"))
    assert [row[1] for row in con.execute("pragma table_info(orders)")] == ["id", "paid"]
    con.close()


def test_sql_is_printed_in_the_chosen_dialect(tmp_path):
    result = _run(tmp_path, SCHEMA, "--dialect", "postgresql")

    assert result.exit_code == 0, result.exception
    assert "CREATE TABLE" in result.output
    assert "BOOLEAN" in result.output


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ("not json", "is not a database schema"),
        ([1], "is not a database schema"),
        ({"name": "p"}, "has no database tables"),
        ({"tables": [{"columns": []}]}, "an entry has no 'name'"),
    ],
)
def test_unusable_input_is_reported(tmp_path, data, message):
    result = _run(tmp_path, data)

    assert result.exit_code == 1
    assert message in result.output
