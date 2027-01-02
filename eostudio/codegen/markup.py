"""Escaping shared by the generators that write JSX, Vue, Svelte and Angular markup."""

from __future__ import annotations

from typing import Any

# Braces start an expression in JSX, Svelte, Vue and Angular; a backtick ends an inline Angular template.
_ENTITIES = str.maketrans(
    {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "{": "&#123;", "}": "&#125;", "`": "&#96;"}
)


def escape_markup(value: Any) -> str:
    """Escape *value* for use as element text or inside a double-quoted attribute."""
    return str(value).translate(_ENTITIES)
