"""Text is escaped in the JSX of the React Native export."""

import ast
import html
import re

from eostudio.codegen.mobile import MobileAppGenerator

TEXT = """if x < y & {count} > "0" it's on"""
COMPONENTS = [
    {"type": "Button", "label": TEXT},
    {"type": "Heading", "label": TEXT},
    {"type": "Text", "text": TEXT},
    {"type": "Card", "label": TEXT},
    {"type": "Container", "children": [{"type": "Badge", "label": TEXT}]},
]


def _body(components):
    screens = [{"name": "Home", "components": components}]
    source = MobileAppGenerator("react_native").generate(screens)["screens/HomeScreen.tsx"]
    return source.split("<ScrollView style={styles.container}>")[1].split("</ScrollView>")[0]


def test_labels():
    raw = re.findall(r"<Text[^>]*>(.*?)</Text>", _body(COMPONENTS))
    assert [html.unescape(text) for text in raw] == [TEXT] * len(COMPONENTS)
    assert not re.search(r"[{}<>]", "".join(raw))


def test_placeholders():
    body = _body([{"type": "Input", "placeholder": TEXT}, {"type": "TextArea", "label": TEXT}])
    raw = re.findall(r'placeholder="(.*?)"', body)
    assert [html.unescape(text) for text in raw] == [TEXT, TEXT]


def test_image_address():
    address = "https://example.com/it's.png?a=1&b=2"
    body = _body([{"type": "Image", "src": address}])
    # These escapes mean the same in Python and JavaScript.
    assert ast.literal_eval(re.search(r"uri: (.*?) \}\}", body).group(1)) == address
