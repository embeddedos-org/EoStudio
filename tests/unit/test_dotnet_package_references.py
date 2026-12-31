"""The MAUI and WinUI project files reference the packages the code needs."""

import xml.etree.ElementTree as ET

from eostudio.codegen.dotnet import DotNetAppGenerator


def _project(target):
    return ET.fromstring(DotNetAppGenerator(target).generate([], "Shop")["Shop.csproj"])


def _packages(target):
    return {p.get("Include"): p.get("Version") for p in _project(target).iter("PackageReference")}


def test_maui():
    assert _packages("maui") == {"Microsoft.Maui.Controls": "$(MauiVersion)"}
    assert _project("maui").findtext("PropertyGroup/ImplicitUsings") == "enable"


def test_winui():
    assert list(_packages("winui")) == ["Microsoft.WindowsAppSDK"]
    assert _packages("winui")["Microsoft.WindowsAppSDK"]


def test_wpf_needs_no_package():
    assert _packages("wpf") == {}
