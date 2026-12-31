"""``EoStudio db`` runs queries against a real SQLite file."""

from __future__ import annotations

import sqlite3

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "app.db"
    con = sqlite3.connect(path)
    con.executescript("create table t(a int); insert into t values (7);")
    con.close()
    return str(path)


def test_select_prints_rows(database):
    result = CliRunner().invoke(cli, ["db", "--database", database, "select a from t"])

    assert result.exit_code == 0, result.exception
    assert "7" in result.output
    assert "(1 rows)" in result.output


def test_insert_is_saved(database):
    result = CliRunner().invoke(cli, ["db", "--database", database, "insert into t values (8)"])

    assert result.exit_code == 0, result.exception
    assert "1 rows affected" in result.output
    con = sqlite3.connect(database)
    assert con.execute("select a from t order by a").fetchall() == [(7,), (8,)]
    con.close()


def test_failed_query_exits_with_the_error(database):
    result = CliRunner().invoke(cli, ["db", "--database", database, "select * from missing"])

    assert result.exit_code == 1
    assert "no such table: missing" in result.output
