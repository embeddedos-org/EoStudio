"""Accepting an inline completion gives correctly indented code."""

from __future__ import annotations

import ast

import pytest

from eostudio.core.ai.inline_completion import CompletionContext, InlineCompletionEngine
from eostudio.core.ai.multi_model_router import RouterConfig


class FakeRouter:
    config = RouterConfig()

    def __init__(self, reply):
        self.reply = reply

    def complete(self, *args, **kwargs):
        return self.reply


def _accept(prefix, reply):
    ctx = CompletionContext(prefix, "", "python", "a.py", prefix.count("\n"), 0)
    result = InlineCompletionEngine(FakeRouter(reply)).complete(ctx)
    return prefix + result.text if result else None


BODY = "    s = sum(xs)\n    return s"


@pytest.mark.parametrize(
    ("prefix", "reply"),
    [
        ("def total(xs):\n", BODY),
        ("def total(xs):\n", "\n" + BODY + "\n"),
        ("def total(xs):\n", "```python\n" + BODY + "\n```"),
        ("def total(xs):\n    ", BODY),
        ("def total(xs):\n    ", BODY.lstrip()),
        ("def total(xs):", "\n" + BODY),
        ("def total(xs):\n", "def total(xs):\n" + BODY),
    ],
)
def test_accepted_block_is_valid_python(prefix, reply):
    code = _accept(prefix, reply)
    ast.parse(code)
    assert code == "def total(xs):\n" + BODY


def test_space_between_words_is_kept_once():
    assert _accept("x = 1\nassert x", " == 1") == "x = 1\nassert x == 1"
    assert _accept("x = 1\nassert ", " x") == "x = 1\nassert x"


def test_blank_reply_gives_no_completion():
    assert _accept("def total(xs):\n", "\n   \n") is None
