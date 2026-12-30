import re
from pathlib import Path

import pytest

pytest.importorskip("tkinter", reason="the editors need tkinter")

import eostudio.gui.editors as editors  # noqa: E402

BOOK = Path(__file__).resolve().parents[2] / "docs" / "book" / "book.md"


def test_every_editor_in_the_book_can_be_imported():
    example = re.search(r"from eostudio\.gui\.editors import \((.*?)\)", BOOK.read_text(encoding="utf-8"), re.S)
    names = re.findall(r"\w+", example.group(1))
    assert sorted(names) == sorted(set(editors.__all__) - {"GUI_AVAILABLE"})
    assert all(isinstance(getattr(editors, name), type) for name in names)
