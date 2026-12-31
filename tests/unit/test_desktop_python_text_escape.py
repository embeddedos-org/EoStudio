"""Generated tkinter and Qt apps must be valid Python whatever text the design holds."""

import ast

import pytest
from eostudio.codegen.desktop import DesktopAppGenerator

TEXT = "Kim's \"C:\\new\" list\nnow"
TYPES = ["Button", "Text", "Input", "Container", "Card", "AppBar", "BottomNav", "List", "Grid", "Image", "Dialog"]
TYPES += ["TabBar", "Unknown"]

targets = pytest.mark.parametrize("target", ["tkinter", "qt"])


def _parse(target, components, screen="Home", app_name="App"):
    screens = [{"name": screen, "components": components}, {"name": "Settings", "components": []}]
    (source,) = DesktopAppGenerator(target).generate(screens, app_name).values()
    return ast.parse(source)


def _strings(tree):
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


@targets
@pytest.mark.parametrize("ctype", TYPES)
def test_component_text_round_trips(target, ctype):
    if (target, ctype) == ("tkinter", "Input"):
        pytest.skip("the tkinter target writes no text for an Input")
    child = {"type": "Text", "label": TEXT}
    tree = _parse(target, [{"type": ctype, "label": TEXT, "children": [child]}])

    assert any(TEXT in s for s in _strings(tree))


@targets
def test_items_tabs_and_app_name_round_trip(target):
    components = [{"type": "List", "items": ["it's one"]}, {"type": "TabBar", "tabs": [{"label": "it's two"}]}]
    strings = _strings(_parse(target, components, app_name="Kim's App"))

    assert {"it's one", "it's two", "it's two content", "Kim's App", "About Kim's App"} <= strings


@targets
def test_screen_name_with_punctuation(target):
    tree = _parse(target, [], screen="What's new?")
    methods = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    called = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr.startswith("_build_")}

    assert "_build_what_s_new_" in methods
    assert called <= methods
    assert "What's new?" in _strings(tree)


@pytest.mark.parametrize("label", ["Email:", "First name*", "E-mail (work)", "2nd address"])
def test_tkinter_input_variable_is_a_plain_assignment(label):
    tree = _parse("tkinter", [{"type": "Input", "label": label}])
    method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_build_home")
    assigned = [n.targets[0].id for n in method.body if isinstance(n, ast.Assign)]
    keywords = [k for n in ast.walk(method) if isinstance(n, ast.Call) for k in n.keywords]

    assert assigned[-1].endswith("_var")
    assert [k.value.id for k in keywords if k.arg == "textvariable"] == [assigned[-1]]


@targets
def test_plain_names_are_unchanged(target):
    methods = {n.name for n in ast.walk(_parse(target, [], screen="Order Details")) if isinstance(n, ast.FunctionDef)}

    assert "_build_order_details" in methods
