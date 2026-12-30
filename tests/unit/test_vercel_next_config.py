"""vercel.json for Next.js must not use the single-page-app settings."""

import json

import pytest

from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget


def _vercel_json(framework):
    config = DeployConfig(target=DeployTarget.VERCEL, framework=framework)
    return json.loads(Deployer().deploy(config).files_generated["vercel.json"])


def test_next_uses_the_nextjs_preset_without_rewrites():
    assert _vercel_json("next") == {"framework": "nextjs", "buildCommand": "npm run build"}


@pytest.mark.parametrize("framework, preset", [("react", "vite"), ("vue", "vue")])
def test_single_page_apps_are_unchanged(framework, preset):
    assert _vercel_json(framework) == {
        "framework": preset,
        "buildCommand": "npm run build",
        "outputDirectory": "dist",
        "rewrites": [{"source": "/(.*)", "destination": "/index.html"}],
    }
