import importlib

import pytest

pytest.importorskip("tkinter", reason="the widgets need tkinter")


def test_the_package_exports_its_widgets():
    widgets = importlib.import_module("eostudio.gui.widgets")
    assert widgets.GUI_AVAILABLE is True
    exported = set(widgets.__all__) - {"GUI_AVAILABLE"}
    assert exported == {"Canvas2D", "ColorPicker", "PropertiesPanel", "TimelineWidget", "ToolBar"}
    assert all(isinstance(getattr(widgets, name), type) for name in exported)
