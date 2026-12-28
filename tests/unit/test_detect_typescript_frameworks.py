"""ProjectManager.detect_project_type() looks past package.json."""

import pytest

from eostudio.core.ide.project_manager import ProjectManager


@pytest.mark.parametrize(
    ("files", "language", "framework"),
    [
        (["tsconfig.json"], "typescript", "node"),
        (["next.config.js", "tsconfig.json"], "typescript", "nextjs"),
        (["next.config.mjs"], "typescript", "nextjs"),
        (["nuxt.config.ts", "tsconfig.json"], "typescript", "nuxt"),
        (["svelte.config.js", "tsconfig.json"], "typescript", "svelte"),
        (["angular.json", "tsconfig.json"], "typescript", "angular"),
        ([], "javascript", "node"),
        (["Cargo.toml"], "rust", "cargo"),
    ],
)
def test_project_with_a_package_json(tmp_path, files, language, framework):
    for name in ["package.json", *files]:
        (tmp_path / name).write_text("{}", encoding="utf-8")
    assert ProjectManager.detect_project_type(str(tmp_path)) == {"language": language, "framework": framework}


def test_python_project(tmp_path):
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    assert ProjectManager.detect_project_type(str(tmp_path))["language"] == "python"
