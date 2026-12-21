"""GitLab CI export: ``needs`` must name jobs, not stages.

GitLab rejects a pipeline whose ``needs`` entry is not the name of a job in
the same pipeline ("undefined need"). ``PipelineBuilder`` names each GitLab
job ``<stage>:<step>``, so a stage that depends on another stage has to list
the jobs of that stage.
"""

from __future__ import annotations

from typing import Dict, List

from eostudio.core.devtools.cicd import CIProvider, PipelineBuilder, PipelineStep


def _parse_gitlab(yaml_text: str) -> Dict[str, List[str]]:
    """Return {job name: needs list} for every job in the export.

    The export is flat (two-space indents, one list item per line), so a
    small line parser is enough and the test does not need PyYAML.
    """
    jobs: Dict[str, List[str]] = {}
    current = None
    in_needs = False
    for line in yaml_text.splitlines():
        if line and not line.startswith(" "):
            key = line[:-1] if line.endswith(":") else line
            current = None if key in ("stages", "variables") else key
            if current is not None:
                jobs[current] = []
            in_needs = False
        elif current is not None and line.startswith("  ") and not line.startswith("   "):
            in_needs = line.strip() == "needs:"
        elif current is not None and in_needs and line.startswith("    - "):
            jobs[current].append(line[len("    - ") :])
    return jobs


def _builder() -> PipelineBuilder:
    builder = PipelineBuilder(CIProvider.GITLAB_CI)
    builder.set_trigger("push", ["main"])
    builder.add_step("build", PipelineStep(name="Compile", command="make"))
    builder.add_step("build", PipelineStep(name="Docs Site", command="make docs"))
    builder.add_step("lint", PipelineStep(name="Ruff", command="ruff check ."))
    test = builder.add_stage("test")
    test.depends_on = ["build"]
    builder.add_step("test", PipelineStep(name="Unit Tests", command="pytest"))
    builder.add_step("test", PipelineStep(name="Integration", command="pytest -m slow"))
    deploy = builder.add_stage("deploy")
    deploy.depends_on = ["test", "lint"]
    builder.add_step("deploy", PipelineStep(name="Upload", command="./deploy.sh"))
    return builder


def test_every_need_is_a_job_in_the_pipeline() -> None:
    jobs = _parse_gitlab(_builder().to_yaml())
    assert jobs, "no jobs parsed"
    for job, needs in jobs.items():
        for need in needs:
            assert need in jobs, f"{job} needs {need!r}, which is not a job"


def test_needs_lists_every_job_of_the_stages_it_depends_on() -> None:
    jobs = _parse_gitlab(_builder().to_yaml())
    assert jobs["build:compile"] == []
    assert jobs["lint:ruff"] == []
    assert jobs["test:unit_tests"] == ["build:compile", "build:docs_site"]
    assert jobs["test:integration"] == ["build:compile", "build:docs_site"]
    assert jobs["deploy:upload"] == ["test:unit_tests", "test:integration", "lint:ruff"]


def test_stage_names_with_spaces_and_slashes() -> None:
    builder = PipelineBuilder(CIProvider.GITLAB_CI)
    builder.set_trigger("push")
    builder.add_step("Build/Release", PipelineStep(name="Package", command="make dist"))
    publish = builder.add_stage("Publish Docs")
    publish.depends_on = ["Build/Release"]
    builder.add_step("Publish Docs", PipelineStep(name="Pages", command="make pages"))
    jobs = _parse_gitlab(builder.to_yaml())
    assert jobs["publish_docs:pages"] == ["build_release:package"]


def test_dependency_on_a_stage_without_steps_needs_nothing() -> None:
    builder = PipelineBuilder(CIProvider.GITLAB_CI)
    builder.set_trigger("push")
    builder.add_stage("prepare")
    run = builder.add_stage("run")
    run.depends_on = ["prepare"]
    builder.add_step("run", PipelineStep(name="Go", command="echo go"))
    text = builder.to_yaml()
    assert "  needs: []" in text
    assert _parse_gitlab(text)["run:go"] == []


def test_github_actions_needs_still_uses_job_ids() -> None:
    builder = PipelineBuilder(CIProvider.GITHUB_ACTIONS)
    builder.set_trigger("push")
    builder.add_step("build", PipelineStep(name="Compile", command="make"))
    test = builder.add_stage("test")
    test.depends_on = ["build"]
    builder.add_step("test", PipelineStep(name="Unit", command="make test"))
    assert "    needs: [build]" in builder.to_yaml()
