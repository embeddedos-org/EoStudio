"""Every input of a generated web-app screen needs its own valid variable."""

import copy
import re

import pytest

from eostudio.codegen.webapp import WebAppGenerator

LABELS = ["Name", "Name", "Class", "2nd address", "", "", "Ref", "Full name"]
EXPECTED = ["name", "name2", "classValue", "field2ndAddress", "field", "field2", "refValue", "fullName"]
INPUTS = [{"type": "Input", "label": label} for label in LABELS]
SCREENS = [{"name": "Home", "components": [*INPUTS[:4], {"type": "Card", "children": INPUTS[4:]}]}]


def _source(frontend, path, screens=SCREENS):
    return WebAppGenerator(frontend).generate(screens, "Shop")[f"frontend/src/screens/{path}"]


def test_react_declares_each_state_once_and_binds_it():
    source = _source("react", "HomeScreen.tsx")

    assert re.findall(r"const \[(\w+), set\w+\] = useState", source) == EXPECTED
    assert re.findall(r"value=\{(\w+)\}", source) == EXPECTED
    declared = re.findall(r"const \[\w+, (set\w+)\]", source)
    assert re.findall(r"=> (set\w+)\(e", source) == declared
    assert len(set(declared)) == len(LABELS)


def test_vue_declares_each_ref_once_and_binds_it():
    source = _source("vue", "HomeScreen.vue")

    assert re.findall(r"const (\w+) = ref\(''\)", source) == EXPECTED
    assert re.findall(r'v-model="(\w+)"', source) == EXPECTED


@pytest.mark.parametrize("frontend, path", [("react", "OtherScreen.tsx"), ("vue", "OtherScreen.vue")])
def test_each_screen_starts_with_fresh_names(frontend, path):
    screens = [*SCREENS, {"name": "Other", "components": [{"type": "Input", "label": "Name"}]}]
    source = _source(frontend, path, screens)

    assert "name2" not in source
    assert "name" in source


def test_the_design_is_not_modified():
    screens = copy.deepcopy(SCREENS)

    WebAppGenerator("react").generate(screens, "Shop")

    assert screens == SCREENS
