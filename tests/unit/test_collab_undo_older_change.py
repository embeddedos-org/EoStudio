"""CollabSession.undo() for changes that are not the newest one in the session."""

from __future__ import annotations

import random

from eostudio.core.collaboration.realtime_collab import CollabSession, Operation, OpType


def _insert(position: int, text: str) -> list[Operation]:
    return [Operation(op_type=OpType.INSERT, position=position, content=text)]


def test_repeated_undo_walks_back_through_the_users_changes():
    session = CollabSession("s")
    session.apply_local("alice", _insert(0, "one "))
    session.apply_local("alice", _insert(4, "two "))

    assert session.undo("alice") is True
    assert session.document == "one "
    assert session.undo("alice") is True
    assert session.document == ""
    assert session.undo("alice") is False


def test_undo_removes_the_text_where_it_is_now():
    session = CollabSession("s")
    session.apply_local("alice", _insert(0, "alice"))
    session.apply_local("bob", _insert(0, "BOB "))

    session.undo("alice")

    assert session.document == "BOB "


def test_undoing_everything_leaves_the_other_users_text():
    """Alice types lower case, Bob upper case, never inside each other's runs."""
    rng = random.Random(7)
    for _ in range(50):
        session = CollabSession("s")
        for step in range(8):
            user, text = rng.choice((("alice", "a"), ("bob", "B")))
            session.apply_local(user, _insert(rng.randint(0, len(session.document)), text))
        bobs = session.document.count("B")

        for step in range(8):
            session.undo("alice")

        assert session.document == "B" * bobs
