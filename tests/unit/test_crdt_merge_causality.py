"""CRDTDocument.merge() reads a position in the text the operation's author had."""

import random

from eostudio.core.collaboration import CRDTDocument


def _synced(text):
    a, b = CRDTDocument("doc"), CRDTDocument("doc")
    b.merge([a.insert(0, text, "a")])
    return a, b


def test_edit_made_after_seeing_the_text_lands_where_it_was_typed():
    a, b = _synced("hello")
    a.merge([b.insert(2, "X", "b")])
    assert a.get_text() == b.get_text() == "heXllo"


def test_concurrent_inserts_at_one_position_converge():
    a, b = _synced("--")
    op_a, op_b = a.insert(1, "A", "a"), b.insert(1, "B", "b")
    a.merge([op_b])
    b.merge([op_a])
    assert a.get_text() == b.get_text()
    assert sorted(a.get_text()) == ["-", "-", "A", "B"]


def test_text_inserted_inside_a_concurrent_delete_survives():
    a, b = _synced("hello")
    op_a, op_b = a.delete(0, 5, "a"), b.insert(2, "X", "b")
    a.merge([op_b])
    b.merge([op_a])
    assert a.get_text() == b.get_text() == "X"


def test_an_operation_is_merged_once():
    a, b = _synced("hello")
    op = b.delete(0, 1, "b")
    a.merge([op])
    a.merge([op])
    assert a.get_text() == "ello"


def test_a_document_from_a_snapshot_keeps_merging():
    a, _ = _synced("hello")
    first = a.get_history()[0]
    c = CRDTDocument.from_snapshot(a.snapshot())
    c.merge([first, a.insert(5, "!", "a")])
    a.merge([c.insert(0, ">", "c")])
    assert a.get_text() == c.get_text() == ">hello!"


def test_three_sites_converge_for_random_edits():
    rng = random.Random(7)
    for _ in range(40):
        docs = {name: CRDTDocument("doc") for name in "abc"}
        ops = []
        for _ in range(12):
            name = rng.choice("abc")
            doc = docs[name]
            size = len(doc.get_text())
            if size and rng.random() < 0.4:
                start = rng.randrange(size)
                ops.append(doc.delete(start, min(rng.randint(1, 3), size - start), name))
            else:
                ops.append(doc.insert(rng.randint(0, size), rng.choice(["x", "yz"]), name))
            if rng.random() < 0.5:
                doc.merge(ops)
        for doc in docs.values():
            rng.shuffle(ops)
            doc.merge(ops)
        assert len({doc.get_text() for doc in docs.values()}) == 1
