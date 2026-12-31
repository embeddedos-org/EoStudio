"""The .NET exports define the App class that starts them."""

import xml.etree.ElementTree as ET

import pytest

from eostudio.codegen.dotnet import DotNetAppGenerator

XAML = {"maui": "http://schemas.microsoft.com/winfx/2009/xaml"}
STARTS = {"maui": "new AppShell()", "wpf": None, "winui": "new MainWindow()"}


def _files(target):
    return DotNetAppGenerator(target).generate([{"name": "Home", "components": []}], "Shop & Co")


@pytest.mark.parametrize("target", DotNetAppGenerator.SUPPORTED_TARGETS)
def test_app_xaml_and_code_behind_agree(target):
    files = _files(target)
    root = ET.fromstring(files["App.xaml"].encode("utf-8"))
    xaml = XAML.get(target, "http://schemas.microsoft.com/winfx/2006/xaml")
    assert root.tag.endswith("}Application")
    assert root.get(f"{{{xaml}}}Class") == "ShopCo.App"
    assert "namespace ShopCo" in files["App.xaml.cs"]
    assert "public partial class App : " in files["App.xaml.cs"]


@pytest.mark.parametrize("target", ["maui", "winui"])
def test_app_opens_an_exported_window(target):
    files = _files(target)
    assert STARTS[target] in files["App.xaml.cs"]
    assert STARTS[target][4:-2] + ".xaml" in files


def test_wpf_startup_uri_is_exported():
    files = _files("wpf")
    assert ET.fromstring(files["App.xaml"]).get("StartupUri") in files
