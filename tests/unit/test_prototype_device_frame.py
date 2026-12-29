"""An exported prototype is shown at the size of the device it was made for."""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from eostudio.core.prototyping.player import PrototypePlayer, PrototypeScreen

NODE = shutil.which("node")

# Runs the page's own script with just enough of a document to follow what it
# does to the device frame, then clicks through every screen.
HARNESS = """
const made = {};
const element = () => ({
  style: {}, children: [], className: '', textContent: '',
  appendChild(child) { this.children.push(child); },
  set innerHTML(_) { this.children = []; },
});
const document = {
  getElementById: (id) => (made[id] ??= element()),
  createElement: element,
};
document.getElementById('device').style = STYLESHEET_SIZE;
const sizes = {};
const record = (id) => { const s = document.getElementById('device').style; sizes[id] = [s.width, s.height]; };
SCRIPT
const order = Object.keys(screens);
record(order[0]);
order.slice(1).forEach((id, i) => { made['nav-dots'].children[i + 1].onclick(); record(id); });
console.log(JSON.stringify(sizes));
"""


def _frame_sizes(*screens: PrototypeScreen) -> dict[str, list[str]]:
    player = PrototypePlayer()
    for screen in screens:
        player.add_screen(screen)
    html = player.export_html()
    script = re.search(r"<script>(.*)</script>", html, re.S)
    size = re.search(r"\.device-frame \{ width: (\w+); height: (\w+);", html)
    assert script is not None and size is not None
    stylesheet_size = json.dumps({"width": size.group(1), "height": size.group(2)})
    run = subprocess.run(
        [NODE, "-e", HARNESS.replace("STYLESHEET_SIZE", stylesheet_size).replace("SCRIPT", script.group(1))],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=True,
    )
    return json.loads(run.stdout)


@pytest.mark.skipif(NODE is None, reason="needs Node.js to run the exported page's script")
class TestDeviceFrame:
    @pytest.mark.parametrize("device", PrototypePlayer.DEVICE_FRAMES)
    def test_frame_has_the_size_of_the_device(self, device: str) -> None:
        info = PrototypePlayer.DEVICE_FRAMES[device]
        sizes = _frame_sizes(PrototypeScreen(id="home", name="Home", device_frame=device))
        assert sizes == {"home": [f"{info['width']}px", f"{info['height']}px"]}

    def test_frame_follows_the_screen_that_is_shown(self) -> None:
        sizes = _frame_sizes(
            PrototypeScreen(id="phone", name="Phone", device_frame="pixel_8"),
            PrototypeScreen(id="tablet", name="Tablet", device_frame="ipad_pro"),
        )
        assert sizes == {"phone": ["412px", "915px"], "tablet": ["1024px", "1366px"]}

    def test_unknown_device_is_shown_as_the_default_phone(self) -> None:
        sizes = _frame_sizes(PrototypeScreen(id="home", name="Home", device_frame="watch"))
        assert sizes == {"home": ["390px", "844px"]}
