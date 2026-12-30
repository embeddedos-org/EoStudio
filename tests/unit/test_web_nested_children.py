"""HTML, React and Vue exports must show everything that is inside a list, grid, bar or form."""

import re

import pytest

from eostudio.codegen.html_css import HTMLCSSGenerator
from eostudio.codegen.react import ReactGenerator
from eostudio.codegen.webapp import WebAppGenerator
from eostudio.templates.samples import BUILTIN_TEMPLATES


def _html(components):
    return HTMLCSSGenerator().generate(components, [])["index.html"]


def _react(components):
    return ReactGenerator().generate(components, [])["src/screens/Home.jsx"]


def _webapp(frontend, extension):
    def render(components):
        files = WebAppGenerator(frontend).generate([{"name": "Home", "components": components}], "Shop")
        return files[f"frontend/src/screens/HomeScreen.{extension}"]

    return render


RENDERERS = {
    "html": _html,
    "react": _react,
    "webapp-react": _webapp("react", "tsx"),
    "webapp-vue": _webapp("vue", "vue"),
}


@pytest.fixture(params=sorted(RENDERERS))
def render(request):
    return RENDERERS[request.param]


@pytest.mark.parametrize("group", ["List", "Grid", "Navbar", "AppBar", "BottomNav", "TabBar", "Form"])
def test_children_of_every_group_are_rendered(render, group):
    source = render([{"type": group, "label": "Group", "children": [{"type": "Button", "label": "Inner"}]}])

    assert source.count(">Inner</button>") == 1


def test_nested_groups_stay_balanced(render):
    item = {"type": "ListItem", "children": [{"type": "Text", "label": "Milk"}, {"type": "Button", "label": "Done"}]}
    source = render([{"type": "List", "label": "Tasks", "children": [item, item]}])

    assert source.count(">Milk</p>") == source.count(">Done</button>") == 2
    for tag in ("div", "ul", "li", "p"):
        assert len(re.findall(rf"<{tag}[ >]", source)) == source.count(f"</{tag}>")


def test_list_items_given_as_text_still_work(render):
    if render in (_html, _react):
        pytest.skip("only the web-app generators read List items")
    source = render([{"type": "List", "items": ["Milk", "Bread"]}])

    assert source.count("<li>") == 2
    assert "<li>Milk</li>" in source


def test_built_in_todo_template_shows_its_tasks(render):
    source = render(BUILTIN_TEMPLATES["todo-app"].components)

    assert "Buy groceries" in source
    assert "Read a book" in source
