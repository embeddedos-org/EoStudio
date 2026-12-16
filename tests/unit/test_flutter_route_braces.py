"""Regression test: Flutter routes map must use single braces, not double.

Regular Python strings treat {{ as literal {{ (not an f-string escape).
The codegen used regular strings for the routes block, producing
``routes: {{ ... }},`` — invalid Dart syntax.
"""

from eostudio.codegen.flutter import FlutterGenerator


def test_routes_map_uses_single_braces():
    gen = FlutterGenerator()
    screens = [
        {"name": "Home", "components": [{"type": "Label", "properties": {"text": "Hi"}}]},
        {"name": "Settings", "components": [{"type": "Label", "properties": {"text": "Cfg"}}]},
    ]
    main_dart = gen._generate_main(screens)

    assert "routes: {" in main_dart, "routes map opening brace missing"
    assert "routes: {{" not in main_dart, (
        "routes map has double opening brace — invalid Dart"
    )
    assert "}," in main_dart
    lines = main_dart.splitlines()
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("routes:"):
            assert stripped == "routes: {", f"unexpected routes line: {stripped!r}"
