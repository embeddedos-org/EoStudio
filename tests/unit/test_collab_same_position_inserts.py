"""Concurrent inserts at one position end in the same order on both sites."""

import pytest

from eostudio.core.collaboration.realtime_collab import CollabSession, Operation, OpType


def _insert(position, text):
    return Operation(OpType.INSERT, position=position, content=text)


def _exchange(document, ops_ann, ops_bob, authors=("ann", "bob")):
    ann, bob = CollabSession("s", document), CollabSession("s", document)
    change_ann = ann.apply_local(authors[0], ops_ann)
    change_bob = bob.apply_local(authors[1], ops_bob)
    ann.apply_remote(change_bob)
    bob.apply_remote(change_ann)
    return ann.document, bob.document


@pytest.mark.parametrize("authors", [("ann", "bob"), ("zoe", "bob"), ("ann", "ann")])
def test_same_position_inserts_converge(authors):
    ann, bob = _exchange("--", [_insert(1, "A")], [_insert(1, "B")], authors)
    assert ann == bob


def test_typed_words_are_not_mixed():
    ann, bob = _exchange("", [_insert(0, "h"), _insert(1, "i")], [_insert(0, "y"), _insert(1, "o")])
    assert ann == bob == "hiyo"


def test_inserts_at_every_pair_of_positions_converge():
    for i in range(4):
        for j in range(4):
            ann, bob = _exchange("abc", [_insert(i, "XX")], [_insert(j, "Y")])
            assert ann == bob, (i, j)
