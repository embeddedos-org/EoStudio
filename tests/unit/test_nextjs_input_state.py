"""Next.js pages must declare the state their inputs are bound to."""

import re

from eostudio.codegen.webapp import WebAppGenerator

SCREENS = [
    {"name": "Home", "components": [{"type": "Input", "label": "Email"}]},
    {"name": "Sign Up", "components": [{"type": "Card", "children": [{"type": "Input", "label": "Full name"}]}]},
]


def _assert_inputs_are_declared(source, name, setter):
    assert "import React, { useState } from 'react';" in source
    assert re.search(rf"^  const \[{name}, {setter}\] = useState\(''\);$", source, re.M)
    assert f"value={{{name}}}" in source
    assert f"{setter}(e.target.value)" in source


def test_first_page_declares_its_input_state():
    files = WebAppGenerator("nextjs").generate(SCREENS, "Shop")

    _assert_inputs_are_declared(files["frontend/src/app/page.tsx"], "email", "setEmail")


def test_other_pages_declare_nested_input_state():
    files = WebAppGenerator("nextjs").generate(SCREENS, "Shop")

    _assert_inputs_are_declared(files["frontend/src/app/sign-up/page.tsx"], "fullName", "setFullName")
