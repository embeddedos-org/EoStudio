"""The React Native export depends on the tools its package.json uses."""

import json

from eostudio.codegen.mobile import MobileAppGenerator

FILES = MobileAppGenerator("react_native").generate([{"name": "Home", "components": []}], "Shop")
PACKAGE = json.loads(FILES["package.json"])
PACKAGES = {**PACKAGE["dependencies"], **PACKAGE["devDependencies"]}


def test_scripts_use_installed_commands():
    commands = {script.split()[0] for script in PACKAGE["scripts"].values()}
    assert commands == {"expo"}
    assert commands <= set(PACKAGES)


def test_main_exists():
    main = PACKAGE["main"]
    if main.startswith("node_modules/"):
        assert main.split("/")[1] in PACKAGES
    else:
        assert main in FILES
    assert "App.tsx" in FILES
