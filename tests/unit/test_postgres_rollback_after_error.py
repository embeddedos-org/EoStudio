"""A failed statement on PostgreSQL must not break the ones after it."""

from __future__ import annotations

from eostudio.core.devtools.database_client import DatabaseClient, DatabaseConfig, DatabaseType


class FakeConnection:
    """Follows PostgreSQL: a failed transaction refuses statements until it is rolled back."""

    def __init__(self) -> None:
        self.closed = 0
        self.failed = False
        self.rollbacks = 0

    def cursor(self) -> FakeCursor:
        return FakeCursor(self)

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        self.failed = False
        self.rollbacks += 1


class FakeCursor:
    description = [("one",)]
    rowcount = 1

    def __init__(self, conn: FakeConnection) -> None:
        self.conn = conn

    def execute(self, sql: str, params: object = None) -> None:
        if self.conn.failed:
            raise RuntimeError("current transaction is aborted")
        if sql == "drop connection":
            self.conn.closed = 2
            raise RuntimeError("server closed the connection unexpectedly")
        if sql == "bad":
            self.conn.failed = True
            raise RuntimeError("syntax error")

    def fetchall(self) -> list[tuple[int]]:
        return [(1,)]


def _client() -> tuple[DatabaseClient, FakeConnection]:
    client = DatabaseClient(DatabaseConfig(db_type=DatabaseType.POSTGRESQL))
    client._conn = conn = FakeConnection()
    return client, conn


def test_query_after_a_failed_statement_runs():
    client, _ = _client()

    assert client.execute("bad").error == "syntax error"

    result = client.execute("SELECT 1")
    assert result.error == ""
    assert result.rows == [[1]]


def test_closed_connection_is_not_rolled_back():
    client, conn = _client()

    assert "server closed" in client.execute("drop connection").error
    assert conn.rollbacks == 0
