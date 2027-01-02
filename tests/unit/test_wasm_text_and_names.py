"""Design text and names must give valid source in the WebAssembly exports."""

import ast
import json
import re

import pytest

from eostudio.codegen.wasm import WasmGenerator

TEXT = 'Open "C:\\temp"\nnow'
COMPONENTS = [{"type": ctype, "label": TEXT} for ctype in ("Button", "Text", "Input", "Badge")]


def _generate(target, app_name="Shop"):
    return WasmGenerator(target).generate([{"name": "Q&A", "components": COMPONENTS}], app_name)


def test_rust_strings_hold_the_original_text():
    source = _generate("wasm-rust")["src/lib.rs"]
    literals = re.findall(r'(?:Some\(|"placeholder", )(".*")\)', source)

    assert len(literals) == 1 + len(COMPONENTS)
    # These escapes mean the same in Rust and Python.
    assert [ast.literal_eval(literal) for literal in literals] == ["Q&A"] + [TEXT] * len(COMPONENTS)


def test_assemblyscript_strings_hold_the_original_text():
    source = _generate("wasm-assemblyscript")["assembly/index.ts"]
    literals = re.findall(r"^  trace\((.*)\);$", source, re.M)

    assert [json.loads(literal) for literal in literals] == [
        "Q&A screen loaded",
        f"Button: {TEXT}",
        f"Text: {TEXT}",
        f"Input: {TEXT}",
    ]


def test_render_function_is_a_valid_identifier_and_is_called():
    source = _generate("wasm-rust")["src/lib.rs"]

    assert "fn render_q_a(doc: &Document, container: &Element) {" in source
    assert "    render_q_a(&doc, &container);" in source


@pytest.mark.parametrize(
    "app_name, crate", [("2048 Game", "app_2048_game"), ("Bob's App", "bob_s_app"), ("Shop", "shop")]
)
def test_crate_name(app_name, crate):
    files = _generate("wasm-rust", app_name)

    assert files["Cargo.toml"].startswith(f'[package]\nname = "{crate}"\n')
    assert f"import init from './{crate}.js';" in files["index.html"]
