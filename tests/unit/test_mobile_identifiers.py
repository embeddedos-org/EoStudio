"""Mobile exports build valid class and file names from any screen name."""

import re
import shutil
import subprocess

import pytest

from eostudio.codegen.flutter import FlutterGenerator
from eostudio.codegen.mobile import MobileAppGenerator

SCREENS = [{"name": n, "components": []} for n in ("Q&A", "2FA setup", "What's new?", "Order-details page")]
CLASSES = ["QA", "X2faSetup", "WhatSNew", "OrderDetailsPage"]


def _generate(target):
    return MobileAppGenerator(target).generate(SCREENS, "3D Viewer")


def _declared(files, pattern):
    return re.findall(pattern, "\n".join(files.values()), re.M)


def test_swift():
    files = _generate("swift")
    assert _declared(files, r"^struct (.+)View: View") == ["Content", *CLASSES]
    assert _declared(files, r"^struct (.+): App") == ["X3dViewerApp"]
    assert "X3dViewerApp.swift" in files


@pytest.mark.skipif(shutil.which("swiftc") is None, reason="Swift is not installed")
def test_swift_parses(tmp_path):
    paths = []
    for name, text in _generate("swift").items():
        paths.append(tmp_path / name.replace("/", "_"))
        paths[-1].write_text(text, encoding="utf-8")
    result = subprocess.run(["swiftc", "-parse", *map(str, paths)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_kotlin():
    files = _generate("kotlin")
    assert _declared(files, r"^class (.+)Fragment : ") == CLASSES
    layouts = [name for name in files if "/fragment_" in name]
    assert len(layouts) == len(SCREENS)
    assert all(re.fullmatch(r"app/src/main/res/layout/fragment_[a-z0-9_]+\.xml", name) for name in layouts)


def test_react_native():
    files = _generate("react_native")
    assert _declared(files, r"^export function (.+)Screen\(") == CLASSES
    assert all(f"screens/{name}Screen.tsx" in files for name in CLASSES)


@pytest.mark.parametrize("files", [_generate("flutter"), FlutterGenerator().generate([], SCREENS)])
def test_flutter(files):
    assert _declared(files, r"^class (.+)Screen extends ") == CLASSES
    imports = re.findall(r"import '(screens/[a-z0-9_]+\.dart)';", files["lib/main.dart"])
    assert len(imports) == len(SCREENS)
    assert all(f"lib/{name}" in files for name in imports)


def test_flutter_package_name():
    assert _generate("flutter")["pubspec.yaml"].startswith("name: app_3d_viewer\n")
