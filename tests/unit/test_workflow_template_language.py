"""A workflow template must use the tools of the language that was asked for."""

from __future__ import annotations

import pytest

from eostudio.core.devtools.devex import CICDIntegration


@pytest.mark.parametrize(
    ("language", "setup", "install", "test"),
    [
        ("python", "uses: actions/setup-python@v5", 'pip install -e ".[dev]"', "pytest tests/ -v"),
        ("node", "uses: actions/setup-node@v4", "npm ci", "npm test"),
        ("rust", "run: rustup update stable", "cargo fetch", "cargo test"),
        ("go", "uses: actions/setup-go@v5", "go mod download", "go test ./..."),
    ],
)
def test_steps_match_the_language(tmp_path, language, setup, install, test):
    workflow = CICDIntegration(str(tmp_path)).generate_workflow("test", language)

    steps = workflow[workflow.index(f"      - name: Set up {language}\n") :].splitlines()
    assert steps[1] == f"        {setup}"
    assert steps[-4:] == [
        "      - name: Install dependencies",
        f"        run: {install}",
        "      - name: Run tests",
        f"        run: {test}",
    ]
    assert ("python" in workflow) == (language == "python")
