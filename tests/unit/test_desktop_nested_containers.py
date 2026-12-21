"""Nested containers in generated tkinter and Qt apps must keep their own parents."""

import ast

import pytest
from eostudio.codegen.desktop import DesktopAppGenerator


def _nest(ctype):
    def wrap(children):
        if ctype == "TabBar":
            return {"type": "TabBar", "tabs": [{"label": "A", "children": children}, {"label": "B", "children": []}]}
        return {"type": ctype, "label": "box", "children": children}

    return [wrap([wrap([{"type": "Text", "label": "inner"}]), {"type": "Text", "label": "outer"}])]


def _screen_body(target, components):
    files = DesktopAppGenerator(target).generate([{"name": "Home", "components": components}], "App")
    (source,) = files.values()
    return next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == "_build_home")


def _calls_on_labels(body):
    """Yield (text, call) for each call that involves a generated label."""
    for call in (n for n in ast.walk(body) if isinstance(n, ast.Call)):
        source = ast.unparse(call)
        for text in ("inner", "outer"):
            if repr(text) in source:
                yield text, call


@pytest.mark.parametrize("target", ["tkinter", "qt"])
@pytest.mark.parametrize("ctype", ["Container", "Card", "TabBar"])
def test_nested_containers_do_not_rebind_a_name(target, ctype):
    body = _screen_body(target, _nest(ctype))
    names = [n.targets[0].id for n in ast.walk(body) if isinstance(n, ast.Assign)]

    assert len(names) == len(set(names))


def test_tkinter_label_after_a_nested_container_stays_in_the_outer_one():
    body = _screen_body("tkinter", _nest("Container"))
    parents = {t: c.args[0].id for t, c in _calls_on_labels(body) if ast.unparse(c.func) == "ttk.Label"}

    assert parents == {"inner": "cont_1_cont_1", "outer": "cont_1"}


def test_qt_container_is_not_added_to_its_own_layout():
    body = _screen_body("qt", _nest("Container"))
    calls = [ast.unparse(n.value) for n in body.body if isinstance(n, ast.Expr)]

    assert "cont_l_0_cont_l_0.addWidget(QLabel('inner'))" in calls
    assert "cont_l_0.addWidget(cont_l_0_cont_0)" in calls
    assert "cont_l_0.addWidget(QLabel('outer'))" in calls
    assert "layout.addWidget(cont_0)" in calls


@pytest.mark.parametrize("target,name", [("tkinter", "cont_1 "), ("qt", "cont_0 ")])
def test_top_level_names_are_unchanged(target, name):
    source = "\n".join(DesktopAppGenerator(target).generate([{"name": "Home", "components": _nest("Container")}]).values())

    assert f"        {name}= " in source
