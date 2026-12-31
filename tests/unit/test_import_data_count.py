"""import_data() must return the number of rows the database accepted."""

from __future__ import annotations

from pathlib import Path

import pytest

from eostudio.core.devtools.database_client import DatabaseClient, DatabaseConfig

CSV = "id,name\n1,ada\n1,bob\n2,eve\n"
JSON = '[{"id": 1, "name": "ada"}, {"id": 1, "name": "bob"}, {"id": 2, "name": "eve"}]'


@pytest.mark.parametrize("fmt, text", [("csv", CSV), ("json", JSON)])
def test_rejected_rows_are_not_counted(tmp_path: Path, fmt: str, text: str) -> None:
    source = tmp_path / f"users.{fmt}"
    source.write_text(text)
    with DatabaseClient(DatabaseConfig()) as db:
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        assert db.import_data("users", str(source), fmt) == 2
        assert db.execute("SELECT name FROM users ORDER BY id").rows == [["ada"], ["eve"]]
        assert db.import_data("no_such_table", str(source), fmt) == 0


def test_complete_import(tmp_path: Path) -> None:
    source = tmp_path / "users.csv"
    source.write_text("id,name\n1,ada\n2,bob\n")
    with DatabaseClient(DatabaseConfig()) as db:
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        assert db.import_data("users", str(source)) == 2
