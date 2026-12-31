"""Row containers are laid out horizontally in the tkinter export."""

import types

from eostudio.codegen.desktop import DesktopAppGenerator


class _Widget:
    """Stands in for every tkinter class and records the last grid() call."""

    def __init__(self, master=None, **options):
        self.master, self.options, self.children, self.cell = master, options, [], None
        if isinstance(master, _Widget):
            master.children.append(self)

    def grid(self, **options):
        self.cell = {**(self.cell or {}), **options}

    def winfo_children(self):
        return list(self.children)

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _positions(container):
    """Run the generated screen and return (row, column) of each child of *container*."""
    screens = [{"name": "Home", "components": [container]}]
    source = DesktopAppGenerator("tkinter").generate(screens)["app.py"]
    source = "\n".join(line for line in source.splitlines() if not line.startswith(("import ", "from ")))
    widgets = types.SimpleNamespace(
        **{n: _Widget for n in ("Tk", "Menu", "StringVar", "Frame", "Label", "Button", "Entry", "LabelFrame")}
    )
    namespace = {"__name__": "app", "tk": widgets, "ttk": widgets, "messagebox": None}
    exec(compile(source, "app.py", "exec"), namespace)
    frame = namespace["App"]._build_home(_Widget(), _Widget())
    box = frame.children[1]
    return [(child.cell["row"], child.cell["column"]) for child in box.children]


CHILDREN = [
    {"type": "Button", "label": "All"},
    {"type": "Container", "children": [{"type": "Text", "label": "nested"}]},
    {"type": "Button", "label": "Done"},
]


def test_row_container_uses_one_row():
    assert _positions({"type": "Container", "direction": "row", "children": CHILDREN}) == [(0, 0), (0, 1), (0, 2)]


def test_column_container_uses_one_column():
    assert _positions({"type": "Container", "children": CHILDREN}) == [(1, 0), (2, 0), (3, 0)]
