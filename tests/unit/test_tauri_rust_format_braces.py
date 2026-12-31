"""The format! calls in the generated Tauri backend escape their JSON braces."""

import ast
import json
import re

from eostudio.codegen.desktop import DesktopAppGenerator


def test_each_command_formats_to_json():
    screens = [{"name": "Home", "components": []}, {"name": "Order Details", "components": []}]
    source = DesktopAppGenerator("tauri").generate(screens)["src-tauri/src/main.rs"]
    literals = re.findall(r'format!\(("(?:[^"\\]|\\.)*")', source)
    # str.format and format! share the rule that {{ and }} stand for literal braces.
    results = [json.loads(ast.literal_eval(literal).format(42)) for literal in literals]
    assert results == [{"screen": "Home", "ts": 42}, {"screen": "Order Details", "ts": 42}]
