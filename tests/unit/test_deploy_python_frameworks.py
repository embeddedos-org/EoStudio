"""FastAPI and Flask projects must get Python deployment files, not Node ones."""

import ast
import json

import pytest

from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget

COMMANDS = {
    "fastapi": "uvicorn app.main:app --host 0.0.0.0 --port 8000",
    "flask": "gunicorn --bind 0.0.0.0:8000 'app:create_app()'",
}


def _files(framework, target=DeployTarget.DOCKER, **options):
    config = DeployConfig(target=target, framework=framework, python_version="3.12", port=8000, **options)
    return Deployer().deploy(config).files_generated


@pytest.mark.parametrize("framework", COMMANDS)
def test_dockerfile_installs_and_runs_the_python_app(framework):
    files = _files(framework)
    lines = files["Dockerfile"].splitlines()

    assert lines[0] == "FROM python:3.12-slim"
    assert "RUN pip install --no-cache-dir -r requirements.txt" in lines
    assert lines[-1] == f"CMD {COMMANDS[framework]}"
    assert "nginx.conf" not in files


@pytest.mark.parametrize("framework", COMMANDS)
@pytest.mark.parametrize("target", list(DeployTarget))
def test_workflow_uses_python(framework, target):
    workflow = _files(framework, target)[".github/workflows/ci.yml"]

    assert "npm" not in workflow
    assert workflow.count("python-version: '3.12'") == 2
    assert "      - run: python -m pytest\n\n  deploy:\n" in workflow


@pytest.mark.parametrize("framework", COMMANDS)
def test_health_check_is_python(framework):
    files = _files(framework)

    assert "api/health.js" not in files
    names = {node.name for node in ast.walk(ast.parse(files["api/health.py"])) if hasattr(node, "name")}
    assert {"healthz", "readyz"} <= names


@pytest.mark.parametrize("framework", COMMANDS)
def test_railway_start_command(framework):
    def command(**options):
        return json.loads(_files(framework, DeployTarget.RAILWAY, **options)["railway.json"])["deploy"]["startCommand"]

    assert command() == COMMANDS[framework]
    assert command(start_command="python serve.py") == "python serve.py"


@pytest.mark.parametrize("framework", ["react", "express"])
def test_node_projects_keep_node_files(framework):
    files = _files(framework)

    assert files["Dockerfile"].startswith("# Build stage\nFROM node:20-alpine")
    assert "nginx.conf" in files
    assert "      - run: npm ci\n      - run: npm run lint\n" in files[".github/workflows/ci.yml"]
