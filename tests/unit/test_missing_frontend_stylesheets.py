"""Every stylesheet a generated frontend imports must be generated too."""

import posixpath
import re

import pytest
from eostudio.codegen.webapp import WebAppGenerator

SCREENS = [{"name": "Home", "components": [{"type": "Card", "label": "Total"}]}, {"name": "Settings", "components": []}]


@pytest.mark.parametrize("frontend", sorted(WebAppGenerator.SUPPORTED_FRONTENDS))
def test_imported_stylesheets_exist(frontend):
    files = WebAppGenerator(frontend).generate(SCREENS, "Shop")
    missing = [
        (path, target)
        for path, source in files.items()
        for target in re.findall(r"import '(\.[^']+\.css)'", source)
        if posixpath.normpath(posixpath.join(posixpath.dirname(path), target)) not in files
    ]

    assert missing == []


@pytest.mark.parametrize("frontend,path", [("svelte", "frontend/src/app.css"), ("nextjs", "frontend/src/app/globals.css")])
def test_stylesheet_matches_the_react_frontend(frontend, path):
    react = WebAppGenerator("react").generate(SCREENS, "Shop")["frontend/src/styles/globals.css"]

    assert ".card {" in react
    assert WebAppGenerator(frontend).generate(SCREENS, "Shop")[path] == react
