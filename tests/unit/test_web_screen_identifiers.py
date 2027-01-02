"""Screen and model names with punctuation or a leading digit must still give valid code."""

import ast
import json
import re

import pytest

from eostudio.codegen.react import ReactGenerator
from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.codegen.webapp import WebAppGenerator
from eostudio.core.animation.timeline import AnimationTimeline

NAMES = ["Home", "Terms & Conditions", "404", "What's new?", "App", "Sign Up"]
SCREENS = [{"name": name, "components": []} for name in NAMES]


def _react():
    return ReactGenerator().generate([], SCREENS)


def _motion():
    return ReactMotionGenerator("framer-motion").generate(AnimationTimeline(), [], SCREENS)


def _webapp():
    files = WebAppGenerator("react").generate(SCREENS, "Shop")
    return {path[len("frontend/") :]: text for path, text in files.items() if path.startswith("frontend/")}


@pytest.mark.parametrize("generate", [_react, _motion, _webapp])
def test_components_are_unique_identifiers_that_match_their_files(generate):
    files = generate()
    app = files.get("src/App.jsx") or files["src/App.tsx"]
    imported = re.findall(r"^import (.+) from './screens/(.+)';$", app, re.M)

    assert len(imported) == len(NAMES)
    names = [name for name, _ in imported]
    assert [name for name in names if not name.isidentifier()] == []
    assert len({*names, "App", "React", "Link", "Route", "Routes"}) == len(NAMES) + 5
    for name, module in imported:
        source = files.get(f"src/screens/{module}.jsx") or files[f"src/screens/{module}.tsx"]
        assert re.search(rf"(function {name}\(|const {name}:)", source)


@pytest.mark.parametrize("generate", [_react, _motion, _webapp])
def test_routes_and_links_use_plain_paths(generate):
    files = generate()
    app = files.get("src/App.jsx") or files["src/App.tsx"]
    paths = ["/", "/terms-conditions", "/404", "/what-s-new", "/app", "/sign-up"]

    assert re.findall(r'<Route path="([^"]*)"', app) == paths
    assert re.findall(r'<Link to="([^"]*)"', app) == paths


@pytest.mark.parametrize("backend", ["fastapi", "flask", "django"])
def test_backend_code_parses_for_unusual_app_and_model_names(backend):
    models = [{"name": "2FA Token", "fields": [{"name": "code", "type": "str"}]}, {"name": "Q&A", "fields": []}]
    files = WebAppGenerator(backend=backend).generate([], "Bob's Shop (beta)", models)

    for path, source in files.items():
        if path.endswith(".py"):
            ast.parse(source, path)


def test_package_name_is_accepted_by_npm():
    files = WebAppGenerator("react").generate([], "Bob's Shop (beta)")

    assert json.loads(files["frontend/package.json"])["name"] == "bob-s-shop-beta"


def test_usual_names_are_unchanged():
    assert ReactGenerator._component_name("user-profile page") == "UserProfilePage"
    assert ReactGenerator._kebab("User_Profile Page") == "user-profile-page"
    assert WebAppGenerator._pascal("user_profile") == "UserProfile"
    assert WebAppGenerator._snake("User Profile-Page") == "user_profile_page"
