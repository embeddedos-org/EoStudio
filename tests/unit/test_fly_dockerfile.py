"""The Fly.io target generates the files its fly.toml builds from."""

from __future__ import annotations

from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget


def test_fly_target_includes_the_dockerfile_and_what_it_copies():
    files = Deployer().deploy(DeployConfig(target=DeployTarget.FLY_IO, port=8080)).files_generated

    assert 'dockerfile = "Dockerfile"' in files["fly.toml"]
    assert "COPY nginx.conf" in files["Dockerfile"]
    assert "listen 8080;" in files["nginx.conf"]
    assert "internal_port = 8080" in files["fly.toml"]
