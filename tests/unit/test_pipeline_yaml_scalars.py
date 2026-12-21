"""PipelineBuilder.to_yaml() must write YAML that reads back as the same strings."""

from __future__ import annotations

from pathlib import Path

import pytest

from eostudio.core.devtools.cicd import CIProvider, PipelineBuilder, PipelineStep

VALUES = ["3.10", "yes", "null", "", "a: b", "x #1", "key:", "*.whl", "plain text", "'quoted' \"twice\"", "\u00e9", " pad "]


def _export(provider: CIProvider, step: PipelineStep, branch: str = "main", name: str = "pipeline") -> dict:
    yaml = pytest.importorskip("yaml")
    builder = PipelineBuilder(provider)
    builder._name = name
    builder._env = dict(step.env)
    builder.set_trigger("push", [branch])
    builder.add_step("test", step)
    return yaml.safe_load(builder.to_yaml())


@pytest.mark.parametrize("value", VALUES)
def test_github_values(value: str) -> None:
    step = PipelineStep(name=value, command=value, env={"V": value}, condition=value or None)
    data = _export(CIProvider.GITHUB_ACTIONS, step, branch=value, name=value)
    written = data["jobs"]["test"]["steps"][-1]
    assert (written["name"], written["run"], written["env"]) == (value, value, {"V": value})
    assert written.get("if", "") == value
    assert data["name"] == value
    assert data["env"] == {"V": value}
    # YAML 1.1 reads the key "on" as True.
    assert data[True]["push"]["branches"] == [value]


@pytest.mark.parametrize("value", VALUES)
def test_gitlab_values(value: str) -> None:
    step = PipelineStep(
        name="Unit", command=value, image=value, env={"V": value}, condition=value, artifacts=[value], cache=[value]
    )
    data = _export(CIProvider.GITLAB_CI, step)
    job = data["test:unit"]
    assert job["script"] == [value.strip()]
    assert job["variables"] == data["variables"] == {"V": value}
    assert job.get("image", "") == value
    assert job["artifacts"]["paths"] == job["cache"]["paths"] == [value]


def test_multi_line_commands() -> None:
    command = "if true; then\n  echo 'a: b'\nfi\n\npytest"
    data = _export(CIProvider.GITHUB_ACTIONS, PipelineStep(name="T", command=command, env={"A": "1"}))
    step = data["jobs"]["test"]["steps"][-1]
    assert step["run"].rstrip("\n") == command
    assert step["env"] == {"A": "1"}
    indented = _export(CIProvider.GITHUB_ACTIONS, PipelineStep(name="T", command="  a\nb"))
    assert indented["jobs"]["test"]["steps"][-1]["run"] == "  a\nb"


def test_exported_text() -> None:
    """The same rules without PyYAML."""
    step = PipelineStep(name="T", command="pip install .\npytest", env={"PYTHON": "3.10"})
    texts = {}
    for provider in (CIProvider.GITHUB_ACTIONS, CIProvider.GITLAB_CI):
        builder = PipelineBuilder(provider)
        builder.set_trigger("push", ["**"])
        builder.add_step("test", step)
        texts[provider] = builder.to_yaml()
    github = texts[CIProvider.GITHUB_ACTIONS]
    assert '      - "**"\n' in github
    assert "        run: |\n          pip install .\n          pytest\n        env:\n" in github
    assert '          PYTHON: "3.10"\n' in github
    assert '    PYTHON: "3.10"\n' in texts[CIProvider.GITLAB_CI]


def test_plain_values_stay_unquoted() -> None:
    builder = PipelineBuilder()
    builder.create_from_template("node-ci")
    text = builder.to_yaml()
    assert "        run: npm ci && npm run build\n" in text
    assert '"' not in text


def test_quoted_pipeline_name_loads_again(tmp_path: Path) -> None:
    builder = PipelineBuilder()
    builder._name = "CI: main"
    path = tmp_path / "ci.yml"
    builder.save(str(path))
    assert builder.load(str(path)).name == "CI: main"


def test_characters_outside_the_bmp_are_not_written_as_surrogate_escapes():
    # YAML rejects the "\ud83d\ude80" pair json.dumps writes by default.
    for provider in (CIProvider.GITHUB_ACTIONS, CIProvider.GITLAB_CI):
        builder = PipelineBuilder(provider)
        builder.add_step("build", PipelineStep(name="Compile", command="echo 🚀"))
        text = builder.to_yaml()
        assert "echo 🚀" in text
        assert "\\ud83d" not in text
