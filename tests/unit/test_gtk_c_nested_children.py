"""Containers and cards keep their children in the GTK C export."""

import re

from eostudio.codegen.gtk import GTKAppGenerator


def _added(components):
    """Return (parent, widget) for every gtk_box_append() call of the page, without its title."""
    source = GTKAppGenerator("gtk-c").generate([{"name": "Home", "components": components}])["main.c"]
    assert source.count("{") == source.count("}")
    page = source.split("build_home_page(void) {")[1].split("GtkWidget *scroll")[0]
    calls = re.findall(r"gtk_box_append\(GTK_BOX\((\w+)\), (.+)\);", page)[1:]
    return [(parent, re.sub(r".*\(\"(.*)\"\)", r"\1", widget)) for parent, widget in calls], page


def test_container_children():
    row = {"type": "Container", "direction": "row", "children": [{"type": "Button", "label": "OK"}]}
    calls, page = _added([row, {"type": "Text", "label": "last"}])
    assert calls == [("box_1", "OK"), ("box", "box_1"), ("box", "last")]
    assert "gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8)" in page


def test_nested_containers():
    inner = {"type": "Container", "children": [{"type": "Text", "label": "inner"}]}
    outer = {"type": "Container", "children": [inner, {"type": "Text", "label": "outer"}]}
    calls, _ = _added([outer])
    assert calls == [("box_2", "inner"), ("box_1", "box_2"), ("box_1", "outer"), ("box", "box_1")]


def test_card():
    calls, page = _added([{"type": "Card", "label": "Account", "children": [{"type": "Text", "label": "Name"}]}])
    assert calls == [("box_1", "Name"), ("box", "frame")]
    assert 'gtk_frame_new("Account")' in page
    assert "gtk_frame_set_child(GTK_FRAME(frame), box_1);" in page


def test_card_without_children_shows_its_label():
    calls, _ = _added([{"type": "Card", "label": "Empty"}])
    assert calls == [("box_1", "Empty"), ("box", "frame")]
