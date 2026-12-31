"""Text is escaped in the Electron page and in the Tauri frontend."""

import html
import re
from html.parser import HTMLParser

from eostudio.codegen.desktop import DesktopAppGenerator

TEXT = """if x<y & {count} > "0" it's on"""
COMPONENTS = [
    {"type": "Button", "label": TEXT},
    {"type": "Input", "placeholder": TEXT},
    {"type": "List", "items": [TEXT]},
    {"type": "Image", "src": "a.png?x=1&y=2", "label": TEXT},
    {"type": "TabBar", "tabs": [{"label": TEXT}]},
    {"type": "Dialog", "label": TEXT},
]
SCREENS = [{"name": TEXT, "components": COMPONENTS}]


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.texts, self.attrs = {}, {}
        self.tag = ""

    def handle_starttag(self, tag, attrs):
        self.tag = tag
        self.attrs.setdefault(tag, []).append(dict(attrs))

    def handle_data(self, data):
        if data.strip():
            self.texts.setdefault(self.tag, []).append(data)


def test_browser_sees_the_text_as_typed():
    page = _Page()
    page.feed(DesktopAppGenerator("electron").generate(SCREENS, TEXT)["index.html"])
    for tag in ("title", "h1", "h2", "li", "p", "button"):
        assert TEXT in page.texts[tag], tag
    assert page.attrs["input"][0]["placeholder"] == TEXT
    assert page.attrs["img"][0]["alt"] == TEXT
    assert page.attrs["img"][0]["src"] == "a.png?x=1&y=2"


def test_navigation_ids_still_match():
    page = _Page()
    page.feed(DesktopAppGenerator("electron").generate(SCREENS)["index.html"])
    assert page.attrs["button"][0]["data-screen"] == page.attrs["section"][0]["id"]


def test_tsx_has_no_raw_text():
    screens = [{"name": "Home & Garden", "components": COMPONENTS}]
    markup = DesktopAppGenerator("tauri").generate(screens, TEXT)["src/App.tsx"].split("  return (")[-1]
    assert "{count}" not in markup
    assert html.unescape(re.search(r"<h1>(.*?)</h1>", markup).group(1)) == TEXT
    assert "<h2>Home &amp; Garden</h2>" in markup
