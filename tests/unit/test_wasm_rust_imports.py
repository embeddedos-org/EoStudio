"""The Rust file of the wasm-rust export must import every type it names.

Each ``render_...`` function takes ``container: &Element``.  Only ``Document``
was imported, and Rust does not compile a file that names an unknown type.
"""

import re

import pytest

from eostudio.codegen.wasm import WasmGenerator

SCREENS = [
    {
        "name": "Home",
        "components": [
            {"type": "Text", "label": "Welcome"},
            {"type": "Input", "label": "Name"},
            {"type": "Button", "label": "Go"},
            {"type": "Card"},
        ],
    },
    {"name": "Settings", "components": []},
]


def _imported(source):
    """Names brought in by ``use web_sys::X;`` or ``use web_sys::{X, Y};``."""
    names = set()
    for group in re.findall(r"^use web_sys::\{?([^};]+)\}?;", source, re.M):
        names.update(name.strip() for name in group.split(","))
    return names


def _parameter_types(source):
    """Types named in the parameters of the generated functions."""
    signatures = re.findall(r"^(?:pub )?fn \w+\(([^)]*)\)", source, re.M)
    return {t for sig in signatures for t in re.findall(r":\s*&?(\w+)", sig)}


@pytest.mark.parametrize("screens", [SCREENS, []])
def test_parameter_types_are_imported(screens):
    source = WasmGenerator("wasm-rust").generate(screens)["src/lib.rs"]
    used = _parameter_types(source)
    assert used == {"Document", "Element"}
    assert used <= _imported(source), f"not imported: {sorted(used - _imported(source))}"


def test_imported_types_are_enabled_features():
    files = WasmGenerator("wasm-rust").generate(SCREENS)
    for name in _imported(files["src/lib.rs"]):
        assert f'"{name}"' in files["Cargo.toml"]
