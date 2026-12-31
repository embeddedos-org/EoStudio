"""The cli-typer template has a "hello" subcommand, as its README and test expect."""

from __future__ import annotations

import ast

from eostudio.core.scaffold import TemplateRegistry


def test_single_command_app_has_a_callback():
    files = TemplateRegistry().get("cli-typer").files
    (source,) = [text for name, text in files.items() if name.endswith("/main.py")]
    decorated = {
        node.name: [ast.unparse(d) for d in node.decorator_list]
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef)
    }
    assert decorated == {"main": ["app.callback()"], "hello": ["app.command()"]}
    assert "hello" in files["README.md"]
