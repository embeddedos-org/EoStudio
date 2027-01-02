"""Row containers are horizontal in the React Native and Android exports."""

import re
import xml.etree.ElementTree as ET

from eostudio.codegen.mobile import MobileAppGenerator

ANDROID = "{http://schemas.android.com/apk/res/android}"
COLUMN = {"type": "Container", "children": [{"type": "Text", "label": "nested"}]}
ROW = {
    "type": "Container",
    "direction": "row",
    "children": [{"type": "Input", "label": "Task"}, {"type": "Button", "label": "Add"}, COLUMN],
}


def _screen(target, path, component):
    return MobileAppGenerator(target).generate([{"name": "Home", "components": [component]}])[path]


def _layout(component):
    source = _screen("kotlin", "app/src/main/res/layout/fragment_home.xml", component)
    # ScrollView > LinearLayout of the screen > LinearLayout of the container
    return ET.fromstring(source.encode("utf-8"))[0][0]


def _size(view):
    return view.get(f"{ANDROID}layout_width"), view.get(f"{ANDROID}layout_weight")


def test_android_row():
    row = _layout(ROW)
    assert row.get(f"{ANDROID}orientation") == "horizontal"
    assert [_size(child) for child in row] == [("0dp", "1")] * 3
    column = row[2]
    assert column.get(f"{ANDROID}orientation") == "vertical"
    assert _size(column[0]) == ("match_parent", None)


def test_android_column():
    column = _layout(COLUMN)
    assert column.get(f"{ANDROID}orientation") == "vertical"
    assert _size(column[0]) == ("match_parent", None)


def test_react_native_row():
    source = _screen("react_native", "screens/HomeScreen.tsx", ROW)
    assert re.findall(r"<View.*?>", source) == ["<View style={styles.row}>", "<View>"]
    assert "style={[styles.input, styles.rowInput]}" in source
    assert re.search(r"  row: \{ flexDirection: 'row'", source)


def test_react_native_column():
    source = _screen("react_native", "screens/HomeScreen.tsx", {**COLUMN, "children": [{"type": "Input"}]})
    assert re.findall(r"<View.*?>", source) == ["<View>"]
    assert "<TextInput style={styles.input} " in source
