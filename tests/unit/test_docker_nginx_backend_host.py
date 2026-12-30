"""The generated nginx.conf must not need a host that the generated compose file does not define."""

import re

from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget


def _files():
    return Deployer().deploy(DeployConfig(target=DeployTarget.DOCKER)).files_generated


def test_every_fixed_proxy_host_is_a_compose_service():
    files = _files()
    services = re.findall(r"^  ([\w-]+):$", files["docker-compose.yml"], re.M)
    fixed_hosts = re.findall(r"proxy_pass https?://([\w.-]+)", files["nginx.conf"])

    assert services == ["my-app"]
    assert set(fixed_hosts) <= set(services)


def test_api_requests_are_still_proxied_to_the_backend():
    location = _files()["nginx.conf"].split("location /api {")[1].split("}")[0]

    assert "set $backend http://backend:8000;" in location
    assert "proxy_pass $backend;" in location
    assert "resolver 127.0.0.11;" in location
