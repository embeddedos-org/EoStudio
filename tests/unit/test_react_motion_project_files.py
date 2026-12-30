"""The animated React exports must contain every file and dependency they refer to."""

import json
import posixpath
import re

import pytest

from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.core.animation.timeline import AnimationTimeline

SCREENS = [
    {"name": "Home", "components": [{"type": "Button", "label": "Buy"}]},
    {"name": "Sign Up", "components": [{"type": "Input", "label": "Email"}]},
]


@pytest.fixture(params=["framer-motion", "gsap"])
def files(request):
    return ReactMotionGenerator(request.param).generate(AnimationTimeline(), [], SCREENS)


def _imports(files):
    for path, source in files.items():
        if path.endswith((".js", ".jsx")):
            for name in re.findall(r"^import (?:.* from )?'([^']+)';$", source, re.M):
                yield path, name


def test_relative_imports_exist(files):
    missing = []
    for path, name in _imports(files):
        if name.startswith("."):
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
            if not {target, target + ".js", target + ".jsx"} & set(files):
                missing.append(f"{path}: {name}")

    assert missing == []


def test_packages_are_declared(files):
    package = json.loads(files["package.json"])
    used = {name.split("/")[0] for _, name in _imports(files) if not name.startswith(".")}
    used |= {command.split()[0] for command in package["scripts"].values()}

    assert used <= set(package["dependencies"])


def test_react_scripts_finds_its_page_and_entry_module(files):
    assert "public/index.html" in files
    assert '<div id="root"></div>' in files["public/index.html"]
    assert "getElementById('root')" in files["src/index.jsx"]
    assert json.loads(files["package.json"])["browserslist"]


def test_app_routes_to_every_screen(files):
    app = files["src/App.jsx"]

    assert re.findall(r'<Route path="([^"]+)"', app) == ["/", "/sign-up"]
    assert re.findall(r'<Link to="([^"]+)">', app) == ["/", "/sign-up"]
    assert "import Home from './screens/Home';" in app
    assert "import SignUp from './screens/SignUp';" in app
