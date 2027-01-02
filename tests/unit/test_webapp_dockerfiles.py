"""Every image that the generated docker-compose.yml builds needs a Dockerfile that fits its service."""

import json
import re

import pytest

from eostudio.codegen.webapp import WebAppGenerator


def _command(dockerfile):
    return json.loads(re.search(r"^CMD (\[.*\])$", dockerfile, re.M).group(1))


@pytest.mark.parametrize("frontend", sorted(WebAppGenerator.SUPPORTED_FRONTENDS))
@pytest.mark.parametrize("backend", sorted(WebAppGenerator.SUPPORTED_BACKENDS))
def test_each_built_service_has_a_dockerfile_that_copies_existing_files(frontend, backend):
    files = WebAppGenerator(frontend, backend).generate([], "Shop")
    contexts = re.findall(r"build: \./(\w+)", files["docker-compose.yml"])

    assert contexts == ["frontend", "backend"]
    for context in contexts:
        assert f"{context}/Dockerfile" in files
        copied = re.findall(r"^COPY (\S+) \./$", files[f"{context}/Dockerfile"], re.M)
        assert copied and all(f"{context}/{name}" in files for name in copied)


def test_node_images_use_a_supported_release():
    """Node 24 gets security fixes until April 2028. Node 20 has had none since April 2026."""
    files = WebAppGenerator("react", "express").generate([], "Shop")
    for service in ("frontend", "backend"):
        assert files[f"{service}/Dockerfile"].startswith("FROM node:24-alpine\n")


@pytest.mark.parametrize("frontend", sorted(WebAppGenerator.SUPPORTED_FRONTENDS))
def test_frontend_listens_on_the_published_port(frontend):
    files = WebAppGenerator(frontend).generate([], "Shop")
    assert "frontend/Dockerfile" in files
    command = _command(files["frontend/Dockerfile"])

    assert "'3000:3000'" in files["docker-compose.yml"]
    assert command[-1] == "3000"
    assert "0.0.0.0" in command
    if command[:2] == ["npm", "run"]:
        assert command[2] in json.loads(files["frontend/package.json"])["scripts"]


@pytest.mark.parametrize(
    "backend, entry",
    [
        ("fastapi", ("app.main:app", "backend/app/main.py")),
        ("flask", ("app:create_app()", "backend/app.py")),
        ("django", ("manage.py", "backend/manage.py")),
        ("express", ("dev", "backend/src/index.ts")),
    ],
)
def test_backend_runs_the_generated_entry_point(backend, entry):
    files = WebAppGenerator(backend=backend).generate([], "Shop")
    argument, path = entry
    assert "backend/Dockerfile" in files

    assert argument in _command(files["backend/Dockerfile"])
    assert path in files
