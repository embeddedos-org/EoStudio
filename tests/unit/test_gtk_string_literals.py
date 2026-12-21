"""The GTK exports are valid source whatever text the design contains."""

from __future__ import annotations

import ast
import re

import pytest

from eostudio.codegen.gtk import GTKAppGenerator

TEXTS = ["Don't save", 'Say "hi"', "C:\\new\\table", "two\nlines", "Größe ×"]
TYPES = ["Button", "Text", "Input", "Card", "Unknown"]


def _generate(target, text):
    screens = [{"name": text, "components": [{"type": t, "label": text} for t in TYPES]}]
    return GTKAppGenerator(target).generate(screens, app_name=text)


@pytest.mark.parametrize("text", TEXTS)
def test_python_export_parses_and_keeps_the_text(text):
    tree = ast.parse(_generate("gtk-python", text)["main.py"])
    strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
    # screen title, tab title, window title, and one or more per component
    assert strings.count(text) >= 3 + len(TYPES)


@pytest.mark.parametrize("text", TEXTS)
def test_c_export_has_closed_strings_and_plain_identifiers(text):
    source = _generate("gtk-c", text)["main.c"]
    literal = r'"(?:[^"\\\n]|\\.)*"'
    assert len(re.findall(literal, source)) >= 3 + len(TYPES)
    assert '"' not in re.sub(literal, "", source)
    assert re.search(r"static GtkWidget \*build_\w+_page\(void\)", source)


def test_plain_labels_are_written_as_before():
    screens = [{"name": "Home", "components": [{"type": "Button", "label": "Save"}]}]
    assert "Gtk.Button(label='Save')" in GTKAppGenerator("gtk-python").generate(screens)["main.py"]
    assert 'gtk_button_new_with_label("Save")' in GTKAppGenerator("gtk-c").generate(screens)["main.c"]
