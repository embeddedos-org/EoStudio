"""The flutter export contains the pubspec.yaml its Dart files need."""

import re

from eostudio.codegen.flutter import FlutterGenerator
from eostudio.codegen.mobile import MobileAppGenerator

SCREENS = [{"name": "Home", "components": []}, {"name": "Settings", "components": []}]


def _section(pubspec, name):
    return re.search(rf"^{name}:\n((?:  .*\n)+)", pubspec, re.M).group(1)


def test_imported_packages_are_dependencies():
    files = FlutterGenerator().generate([], SCREENS)
    dart = "\n".join(text for name, text in files.items() if name.endswith(".dart"))
    imported = set(re.findall(r"import 'package:(\w+)/", dart))
    declared = set(re.findall(r"^  (\w+):", _section(files["pubspec.yaml"], "dependencies"), re.M))
    assert imported == declared == {"flutter"}


def test_package_name_and_sdk_range():
    pubspec = FlutterGenerator().generate([], SCREENS)["pubspec.yaml"]
    assert re.match(r"name: [a-z][a-z0-9_]*\n", pubspec)
    mobile = MobileAppGenerator("flutter").generate(SCREENS)["pubspec.yaml"]
    assert _section(pubspec, "environment") == _section(mobile, "environment")
