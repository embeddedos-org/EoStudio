"""`workspace health` gives the same answer wherever the workspace folder is."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from eostudio.cli.main import cli
from eostudio.core.ai.workspace_intelligence import WorkspaceIntelligence

# Folders a workspace may sit in. Each name holds "test" or the name of a
# source file somewhere above the workspace.
PARENTS = ["work", "latest", "tests", "contest-2026", "cart-service", "Testing"]


def _project(root: Path, with_tests: bool) -> Path:
    """A workspace with two modules and, if asked, a test for the first."""
    root.mkdir(parents=True)
    (root / "shop").mkdir()
    (root / "shop" / "cart.py").write_text("def total(xs):\n    return sum(xs)\n", encoding="utf-8")
    (root / "shop" / "orders.py").write_text("def place(order):\n    return order\n", encoding="utf-8")
    if with_tests:
        (root / "tests").mkdir()
        (root / "tests" / "test_cart.py").write_text(
            "from shop.cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n",
            encoding="utf-8",
        )
    return root


def _health(root: Path):
    wi = WorkspaceIntelligence(str(root))
    wi.index()
    return wi.analyze_health()


def _missing(root: Path, health) -> list:
    base = root.resolve()
    return sorted(Path(p).resolve().relative_to(base).as_posix() for p in health.missing_tests)


@pytest.mark.parametrize("parent", PARENTS)
def test_modules_without_tests_are_listed(tmp_path, parent):
    root = _project(tmp_path / parent / "app", with_tests=False)
    health = _health(root)
    assert _missing(root, health) == ["shop/cart.py", "shop/orders.py"]
    assert "Add tests for 2 untested module(s)" in health.suggestions
    assert health.score == 96


@pytest.mark.parametrize("parent", PARENTS)
def test_only_the_untested_module_is_listed(tmp_path, parent):
    root = _project(tmp_path / parent / "app", with_tests=True)
    health = _health(root)
    assert _missing(root, health) == ["shop/orders.py"]
    assert "Add tests for 1 untested module(s)" in health.suggestions
    assert health.score == 98


def test_a_test_folder_inside_the_workspace_still_counts(tmp_path):
    root = _project(tmp_path / "work" / "app", with_tests=True)
    (root / "testing").mkdir()
    (root / "testing" / "helpers.py").write_text("def make():\n    return 1\n", encoding="utf-8")
    assert _missing(root, _health(root)) == ["shop/orders.py"]


@pytest.mark.parametrize("parent", ["work", "latest"])
def test_the_command_lists_the_untested_modules(tmp_path, parent):
    root = _project(tmp_path / parent / "app", with_tests=False)
    result = CliRunner().invoke(cli, ["workspace", "health", "--path", str(root), "--json"])
    assert result.exit_code == 0, result.output
    report = json.loads(result.output)
    assert sorted(Path(p).name for p in report["missing_tests"]) == ["cart.py", "orders.py"]
    assert report["score"] == 96
