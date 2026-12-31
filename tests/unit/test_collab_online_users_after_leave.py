"""CollabSession.online_users follows leave() and join()."""

from __future__ import annotations

from eostudio.core.collaboration.realtime_collab import CollabSession


def _online(session):
    return [u.user_id for u in session.online_users]


def test_user_who_left_is_not_online_until_they_rejoin():
    session = CollabSession("s")
    session.join("u1", "Alice")
    session.join("u2", "Bob")

    session.leave("u2")
    assert _online(session) == ["u1"]

    session.join("u2", "Bob")
    assert _online(session) == ["u1", "u2"]
