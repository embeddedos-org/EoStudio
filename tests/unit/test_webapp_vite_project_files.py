"""React and Vue web apps must contain the files their own npm scripts start from."""

import json
import re

import pytest

from eostudio.codegen.webapp import WebAppGenerator


@pytest.fixture(params=["react", "vue"])
def project(request):
    return request.param, WebAppGenerator(request.param).generate([], "Fish & Chips")


def test_page_loads_the_entry_module_into_the_mounted_element(project):
    framework, files = project
    assert "frontend/index.html" in files
    page = files["frontend/index.html"]
    entry = files["frontend" + re.search(r'<script type="module" src="([^"]+)">', page).group(1)]
    root_id = re.search(r'<div id="([^"]+)"></div>', page).group(1)

    mount = {"react": f"getElementById('{root_id}')", "vue": f"mount('#{root_id}')"}[framework]
    assert mount in entry
    assert "<title>Fish &amp; Chips</title>" in page


def test_vite_config_uses_the_declared_plugin(project):
    framework, files = project
    dev_dependencies = json.loads(files["frontend/package.json"])["devDependencies"]
    assert "frontend/vite.config.ts" in files
    imports = re.findall(r"from '([^']+)'", files["frontend/vite.config.ts"])

    assert imports == ["vite", f"@vitejs/plugin-{framework}"]
    assert set(imports) <= set(dev_dependencies)


def test_typescript_has_a_project_to_check(project):
    framework, files = project
    assert "tsc" in json.loads(files["frontend/package.json"])["scripts"]["build"]
    assert "frontend/tsconfig.json" in files
    config = json.loads(files["frontend/tsconfig.json"])

    assert config["include"] == ["src"]
    assert config["compilerOptions"]["noEmit"] is True
    assert config["compilerOptions"]["jsx"] == ("react-jsx" if framework == "react" else "preserve")


def test_vue_uses_a_type_checker_that_supports_current_typescript():
    files = WebAppGenerator(frontend="vue").generate([], "Shop")
    dev_dependencies = json.loads(files["frontend/package.json"])["devDependencies"]
    # vue-tsc 1 stops with "Search string not found" on the TypeScript that ^5.3 installs today.
    assert dev_dependencies["vue-tsc"].startswith("^2.")
