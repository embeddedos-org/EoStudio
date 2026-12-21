"""The generated MaterialApp must not set ``home`` next to a ``/`` route."""

import re

from eostudio.codegen.flutter import FlutterGenerator


def _main_dart(screens):
    return FlutterGenerator().generate([], screens)["lib/main.dart"]


def test_first_screen_is_the_root_route_and_home_is_not_set():
    main = _main_dart([{"name": "Home", "components": []}, {"name": "Settings", "components": []}])

    assert "'/': (context) => const HomeScreen()," in main
    # Flutter asserts that ``home`` is null when ``routes`` has a "/" entry.
    assert not re.search(r"^\s*home:", main, re.M)


def test_default_screen_is_still_reachable():
    main = _main_dart([])

    assert "'/': (context) => const HomeScreen()," in main
    assert not re.search(r"^\s*home:", main, re.M)
