"""SmartDiff hunks start on the line that changed, and render_unified
produces a unified diff that applies back to the new text."""

from __future__ import annotations

import random
import re
from typing import List

import pytest

from eostudio.core.ide.smart_diff import SmartDiff

_HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@$")


def _lines(n: int, prefix: str = "line") -> List[str]:
    return [f"{prefix}{i}\n" for i in range(1, n + 1)]


def _apply(old: List[str], diff: str) -> List[str]:
    """Apply a unified diff strictly: every '-' line must be in ``old`` at
    the position the hunk header gives, and every hunk's counts must match
    its body. Returns the patched lines (without line endings)."""
    src = [line.rstrip("\n") for line in old]
    out: List[str] = []
    pos = 0  # next unread index into src
    body = diff.split("\n")[3:]  # skip '--- a', '+++ b', ''
    i = 0
    while i < len(body):
        m = _HEADER.match(body[i])
        assert m, f"expected a hunk header, got {body[i]!r}"
        o_start = int(m.group(1))
        o_count = int(m.group(2)) if m.group(2) is not None else 1
        n_count = int(m.group(4)) if m.group(4) is not None else 1
        # Unified convention: with a count of 0 the start is the line
        # *before* the hunk; otherwise it is the hunk's first line.
        first = o_start if o_count == 0 else o_start - 1
        assert first >= pos, "hunks overlap or go backwards"
        out.extend(src[pos:first])
        pos = first
        i += 1
        removed = added = 0
        while i < len(body) and not body[i].startswith("@@"):
            tag, text = body[i][:1], body[i][1:]
            if tag == "-":
                assert src[pos] == text, f"line {pos + 1}: expected {text!r}, found {src[pos]!r}"
                pos += 1
                removed += 1
            elif tag == "+":
                out.append(text)
                added += 1
            else:
                assert tag == " ", f"bad diff line {body[i]!r}"
                assert src[pos] == text
                out.append(text)
                pos += 1
                removed += 1
                added += 1
            i += 1
        assert (removed, added) == (o_count, n_count), "hunk counts do not match its body"
    out.extend(src[pos:])
    return out


def test_single_changed_line_is_reported_at_its_line_number() -> None:
    old = _lines(10)
    new = list(old)
    new[4] = "LINE5\n"
    result = SmartDiff().compare_text("".join(old), "".join(new))
    assert len(result.hunks) == 1
    hunk = result.hunks[0]
    assert (hunk.old_start, hunk.new_start) == (5, 5)
    assert hunk.old_lines == ["line5\n"]
    assert hunk.new_lines == ["LINE5\n"]
    assert "@@ -5,1 +5,1 @@" in SmartDiff().render_unified(result)


def test_unchanged_lines_between_two_changes_are_not_dropped() -> None:
    old = _lines(12)
    new = list(old)
    new[3] = "LINE4\n"
    new[6] = "LINE7\n"  # two unchanged lines (5, 6) in between
    diff = SmartDiff()
    result = diff.compare_text("".join(old), "".join(new))
    assert [(h.old_start, h.new_start) for h in result.hunks] == [(4, 4), (7, 7)]
    assert _apply(old, diff.render_unified(result)) == [x.rstrip("\n") for x in new]


def test_pure_insertion_and_deletion_headers() -> None:
    old = _lines(6)
    diff = SmartDiff()

    inserted = old[:3] + ["new-a\n", "new-b\n"] + old[3:]
    text = diff.render_unified(diff.compare_text("".join(old), "".join(inserted)))
    assert "@@ -3,0 +4,2 @@" in text
    assert _apply(old, text) == [x.rstrip("\n") for x in inserted]

    deleted = old[:2] + old[4:]
    text = diff.render_unified(diff.compare_text("".join(old), "".join(deleted)))
    assert "@@ -3,2 +2,0 @@" in text
    assert _apply(old, text) == [x.rstrip("\n") for x in deleted]


@pytest.mark.parametrize("seed", range(200))
def test_rendered_diff_applies_back_to_the_new_text(seed: int) -> None:
    rng = random.Random(seed)
    old = _lines(rng.randint(0, 40))
    new = list(old)
    for _ in range(rng.randint(1, 6)):
        op = rng.choice(("replace", "insert", "delete"))
        at = rng.randint(0, len(new))
        if op == "insert" or not new:
            new[at:at] = [f"ins{seed}-{rng.randint(0, 999)}\n" for _ in range(rng.randint(1, 3))]
        elif op == "delete":
            del new[min(at, len(new) - 1) : min(at, len(new) - 1) + rng.randint(1, 3)]
        else:
            at = min(at, len(new) - 1)
            new[at] = f"rep{seed}-{rng.randint(0, 999)}\n"
    diff = SmartDiff()
    result = diff.compare_text("".join(old), "".join(new))
    assert _apply(old, diff.render_unified(result)) == [x.rstrip("\n") for x in new]
