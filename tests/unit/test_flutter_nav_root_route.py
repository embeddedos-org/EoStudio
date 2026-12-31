"""Every route a generated Flutter button pushes must be registered in main.dart."""

import re

from eostudio.codegen.flutter import FlutterGenerator

SCREENS = [{"name": n, "components": []} for n in ("Home", "Order Details", "Settings")]


def test_pushed_routes_are_registered():
    files = FlutterGenerator().generate([], SCREENS)
    registered = set(re.findall(r"'(/[^']*)': \(context\)", files["lib/main.dart"]))
    pushed = {
        route
        for name, source in files.items()
        if name.startswith("lib/screens/")
        for route in re.findall(r"pushNamed\(context, '([^']*)'\)", source)
    }

    assert registered == {"/", "/order_details", "/settings"}
    assert pushed == registered


def test_button_back_to_the_first_screen_uses_the_root_route():
    settings = FlutterGenerator().generate([], SCREENS)["lib/screens/settings_screen.dart"]
    button = settings[: settings.index("Go to Home")]

    assert "Navigator.pushNamed(context, '/')," in button
