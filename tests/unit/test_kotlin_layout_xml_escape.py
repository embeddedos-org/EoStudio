"""Generated Android layouts must be well-formed XML whatever the label holds."""

import xml.etree.ElementTree as ET

import pytest
from eostudio.codegen.mobile import MobileAppGenerator

ANDROID = "{http://schemas.android.com/apk/res/android}"
LABEL = 'Terms & "Conditions" <2 pages>'


def _layout(components):
    files = MobileAppGenerator("kotlin").generate([{"name": "Home", "components": components}])
    return ET.fromstring(files["app/src/main/res/layout/fragment_home.xml"].encode("utf-8"))


@pytest.mark.parametrize(
    "ctype,attribute",
    [("Button", "text"), ("Heading", "text"), ("Text", "text"), ("Input", "hint"), ("TextArea", "hint"), ("Link", "text")],
)
def test_label_round_trips_through_the_layout(ctype, attribute):
    root = _layout([{"type": ctype, "label": LABEL}])

    assert [e.get(ANDROID + attribute) for e in root.iter() if e.get(ANDROID + attribute)] == [LABEL]


def test_nested_label_round_trips():
    root = _layout([{"type": "Card", "children": [{"type": "Text", "label": "Q&A"}]}])

    assert root.find(".//TextView").get(ANDROID + "text") == "Q&A"
