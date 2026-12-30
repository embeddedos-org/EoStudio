"""Every Gradle plugin in the Compose Desktop export has a version."""

import re

from eostudio.codegen.desktop import DesktopAppGenerator


def test_plugins_have_versions():
    gradle = DesktopAppGenerator("compose_desktop").generate([{"name": "Home", "components": []}])["build.gradle.kts"]
    block = re.search(r"plugins \{\n(.*?)\n\}", gradle, re.S).group(1)
    versions = dict(re.findall(r'^    (\w+\("[^"]+"\)) version "(\d+\.\d+\.\d+)"$', block, re.M))
    assert len(versions) == len(block.splitlines()) == 3
    assert versions['kotlin("jvm")'] == versions['id("org.jetbrains.kotlin.plugin.compose")']
