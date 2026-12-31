"""Nested containers keep their structure in the GTK Python export."""

import types

from eostudio.codegen.gtk import GTKAppGenerator


class _Widget:
    """Stands in for every GTK class and records its children."""

    def __init__(self, label="", **options):
        self.label, self.children = label, []

    def append(self, child):
        self.children.append(child)

    set_child = append

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _tree(widget):
    return [_tree(child) if child.children else child.label for child in widget.children]


def _page(components):
    source = GTKAppGenerator("gtk-python").generate([{"name": "Home", "components": components}])["main.py"]
    source = "\n".join(line for line in source.splitlines() if not line.startswith(("import ", "from ", "gi.")))
    gtk = types.SimpleNamespace(
        Orientation=types.SimpleNamespace(VERTICAL=0, HORIZONTAL=1),
        **{n: _Widget for n in ("Box", "Label", "Button", "Frame", "ScrolledWindow")},
    )
    adw = types.SimpleNamespace(Application=object, ApplicationWindow=object)
    namespace = {"__name__": "main", "Gtk": gtk, "Adw": adw}
    exec(compile(source, "main.py", "exec"), namespace)
    scroll = namespace["MainWindow"]._build_home(None)
    return _tree(scroll.children[0])


def _text(label):
    return {"type": "Text", "label": label}


def test_nested_containers():
    inner = {"type": "Container", "children": [_text("inner")]}
    outer = {"type": "Container", "children": [inner, _text("outer")]}
    assert _page([outer, _text("last")]) == ["Home", [["inner"], "outer"], "last"]


def test_nested_cards():
    inner = {"type": "Card", "label": "B", "children": [_text("inner")]}
    outer = {"type": "Card", "label": "A", "children": [inner, _text("outer")]}
    assert _page([outer]) == ["Home", [[[["inner"]], "outer"]]]
