"""The WinUI main window shows the page that is selected in its menu."""

import re
import xml.etree.ElementTree as ET

from eostudio.codegen.dotnet import DotNetAppGenerator

SCREENS = [{"name": "Home", "components": []}, {"name": "Order details", "components": []}]
FILES = DotNetAppGenerator("winui").generate(SCREENS, "My Shop")
WINDOW = ET.fromstring(FILES["MainWindow.xaml"].encode("utf-8"))
UI = "{http://schemas.microsoft.com/winfx/2006/xaml/presentation}"
X = "{http://schemas.microsoft.com/winfx/2006/xaml}"
CODE = FILES["MainWindow.xaml.cs"]


def test_selection_handler_exists():
    view = WINDOW.find(f"{UI}NavigationView")
    assert f"private void {view.get('SelectionChanged')}(" in CODE
    assert f"{view.get(X + 'Name')}.SelectedItem = {view.get(X + 'Name')}.MenuItems[0];" in CODE
    assert view.get("IsSettingsVisible") == "False"


def test_the_first_page_is_selected_only_if_there_is_one():
    """MenuItems[0] throws when the menu is empty, and the app would not start."""
    guarded = r"if \(Navigation\.MenuItems\.Count > 0\)\s+Navigation\.SelectedItem = Navigation\.MenuItems\[0\];"
    for screens in ([], SCREENS):
        code = DotNetAppGenerator("winui").generate(screens, "My Shop")["MainWindow.xaml.cs"]
        assert re.search(guarded, code)
        assert code.count("MenuItems[0]") == 1


def test_every_item_leads_to_a_page():
    frame = WINDOW.find(f".//{UI}Frame").get(f"{X}Name")
    pattern = re.search(frame + r'\.Navigate\(System\.Type\.GetType\(\$"(.+)"\)\);', CODE).group(1)
    tags = [item.get("Tag") for item in WINDOW.iter(f"{UI}NavigationViewItem")]
    assert len(tags) == 2
    for tag in tags:
        namespace, name = pattern.replace("{item.Tag}", tag).rsplit(".", 1)
        code = FILES[f"Views/{name}.xaml.cs"]
        assert f"namespace {namespace};" in code
        assert f"class {name} : " in code
