"""The React export must be a project that npm can install and start."""

import json
import re

import pytest

from eostudio.codegen.react import ReactGenerator

SCREENS = [{"name": "Home", "components": [{"type": "Input", "label": "Email"}]}, {"name": "About", "components": []}]


@pytest.mark.parametrize("screens", [[], SCREENS])
def test_every_imported_package_and_script_command_is_declared(screens):
    files = ReactGenerator().generate([{"type": "Button", "label": "Buy"}], screens)
    assert "package.json" in files
    package = json.loads(files["package.json"])
    source = "\n".join(text for path, text in files.items() if path.endswith(".jsx"))
    used = {name.split("/")[0] for name in re.findall(r" from '([^'.][^']*)';", source)}
    used |= {command.split()[0] for command in package["scripts"].values()}

    assert used == {"react", "react-dom", "react-router-dom", "react-scripts"}
    assert used <= set(package["dependencies"])


def test_page_has_the_element_the_app_mounts_on():
    files = ReactGenerator().generate([], [])
    assert "public/index.html" in files
    root_id = re.search(r"getElementById\('([^']+)'\)", files["src/index.jsx"]).group(1)

    assert f'<div id="{root_id}"></div>' in files["public/index.html"]
