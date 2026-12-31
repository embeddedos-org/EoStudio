"""Component text must stay inside its string literal in generated Dart."""

import re

import pytest
from eostudio.codegen.flutter import FlutterGenerator
from eostudio.codegen.mobile import MobileAppGenerator

# A single-quoted Dart literal holding no raw quote, newline or ``$``.
LITERAL = r"'(?:[^'\\$\n]|\\.)*'"


def _flutter(components):
    return FlutterGenerator().generate(components, [])["lib/screens/home_screen.dart"]


def _mobile(components):
    files = MobileAppGenerator("flutter").generate([{"name": "Home", "components": components}])
    return files["lib/screens/home_screen.dart"]


generators = pytest.mark.parametrize("generate", [_flutter, _mobile])


@generators
@pytest.mark.parametrize("ctype", ["Button", "Heading", "Text", "Input", "TextArea", "Card", "Image", "Unknown"])
def test_quote_and_dollar_do_not_end_the_literal(generate, ctype):
    source = generate([{"type": ctype, "label": "Don't pay $5", "src": "https://x.test/a'b$c.png"}])

    without_literals = re.sub(LITERAL, "", source)
    assert "'" not in without_literals
    assert "$" not in without_literals


@generators
def test_text_is_escaped_the_way_dart_reads_it(generate):
    source = generate([{"type": "Text", "label": "Don't pay $5\nC:\\new"}])

    assert r"Text('Don\'t pay \$5\nC:\\new'" in source


@generators
def test_placeholder_is_escaped_once(generate):
    source = generate([{"type": "Input", "label": "a", "placeholder": "What's new?"}])

    assert r"labelText: 'What\'s new?'," in source


def test_app_name_is_escaped_in_the_title():
    main = MobileAppGenerator("flutter").generate([], app_name="Kim's Shop")["lib/main.dart"]

    assert r"title: 'Kim\'s Shop'," in main
