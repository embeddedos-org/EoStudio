"""The Tauri export contains the files its own sources and scripts use."""

import json
import posixpath
import re

from eostudio.codegen.desktop import DesktopAppGenerator

FILES = DesktopAppGenerator("tauri").generate([{"name": "Home", "components": []}], "Tom & Co")


def test_relative_imports_resolve():
    for path in ("src/main.tsx", "src/App.tsx"):
        for target in re.findall(r"(?:from|import) '(\./[^']+)'", FILES[path]):
            resolved = posixpath.join("src", target[2:])
            assert resolved in FILES or resolved + ".tsx" in FILES, target


def test_page_loads_the_frontend():
    page = FILES["index.html"]
    assert 'id="root"' in page
    assert re.search(r'<script type="module" src="/([^"]+)"', page).group(1) in FILES
    assert "<title>Tom &amp; Co</title>" in page


def test_build_files():
    assert "tauri_build::build()" in FILES["src-tauri/build.rs"]
    assert json.loads(FILES["tsconfig.json"])["compilerOptions"]["jsx"] == "react-jsx"
    port = re.search(r"port: (\d+)", FILES["vite.config.ts"]).group(1)
    assert json.loads(FILES["src-tauri/tauri.conf.json"])["build"]["devPath"].endswith(":" + port)
