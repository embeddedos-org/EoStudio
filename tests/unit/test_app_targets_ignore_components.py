"""App targets of generate_code() use the project's components when there are no screens."""

import pytest

from eostudio.codegen import generate_code
from eostudio.formats.project import EoStudioProject

TARGETS = [
    "mobile-kotlin",
    "desktop-tauri",
    "webapp-vue-flask",
    "desktop-maui",
    "desktop-gtk-python",
    "game-unity",
    "wasm-rust",
]


def _generate(tmp_path, target, scene=None):
    project = EoStudioProject(name="Shop")
    project.add_component({"type": "Button", "label": "Checkout"})
    if scene:
        project.add_scene("Main", scene)
    path = tmp_path / "shop.EoStudio"
    project.save(str(path))
    return "\n".join(generate_code(str(path), target, str(tmp_path / "out")).values())


@pytest.mark.parametrize("target", TARGETS)
def test_components_reach_the_app(tmp_path, target):
    assert "Checkout" in _generate(tmp_path, target)


@pytest.mark.parametrize("target", TARGETS)
def test_screens_still_win(tmp_path, target):
    scene = {"screens": [{"name": "Cart", "components": [{"type": "Button", "label": "Pay"}]}]}
    source = _generate(tmp_path, target, scene)
    assert "Pay" in source
    assert "Checkout" not in source
