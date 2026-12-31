"""``EoStudio workspace search --kind`` lists only symbols of that kind."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

import pytest
from click.testing import CliRunner, Result

from eostudio.cli.main import cli


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    (tmp_path / "users.py").write_text(
        "class UserStore:\n"
        '    """Keeps the users."""\n'
        "\n"
        "    def add_user(self, user):\n"
        "        self.last_user = user\n"
        "\n"
        "\n"
        "def load_users(path):\n"
        "    return []\n",
        encoding="utf-8",
    )
    (tmp_path / "menu.ts").write_text(
        "export class UserMenu {}\nexport function renderUser(user) {}\n",
        encoding="utf-8",
    )
    return tmp_path


def search(workspace: Path, *args: str) -> Result:
    return CliRunner().invoke(cli, ["workspace", "search", *args, "--path", str(workspace)])


def listed(result: Result) -> List[Tuple[str, str]]:
    """The ``[kind] name`` lines of the output, sorted."""
    assert result.exit_code == 0, result.output
    return sorted(re.findall(r"^  \[(\w+)\] (.*)$", result.output, flags=re.MULTILINE))


def test_kind_class_lists_only_classes(workspace: Path) -> None:
    assert listed(search(workspace, "user", "--kind", "class")) == [("class", "UserMenu"), ("class", "UserStore")]


def test_kind_function_lists_only_functions(workspace: Path) -> None:
    assert listed(search(workspace, "user", "--kind", "function")) == [
        ("function", "add_user"),
        ("function", "load_users"),
        ("function", "renderUser"),
    ]


def test_kind_ignores_case(workspace: Path) -> None:
    assert listed(search(workspace, "user", "--kind", "Class")) == [("class", "UserMenu"), ("class", "UserStore")]


def test_result_shows_location_and_docstring(workspace: Path) -> None:
    result = search(workspace, "UserStore", "--kind", "class")
    assert "Found 1 result(s) for 'UserStore':" in result.output
    assert "users.py:1\n" in result.output
    assert "    Keeps the users.\n" in result.output


def test_class_is_found_behind_many_functions(workspace: Path) -> None:
    # Without a kind the list stops after 10 results, and shorter names come first.
    functions = "".join(f"def user{n}():\n    pass\n" for n in range(60))
    (workspace / "many.py").write_text(functions, encoding="utf-8")
    assert listed(search(workspace, "user", "--kind", "class")) == [("class", "UserMenu"), ("class", "UserStore")]


def test_kind_keeps_the_limit_of_ten_results(workspace: Path) -> None:
    functions = "".join(f"def user{n}():\n    pass\n" for n in range(60))
    (workspace / "many.py").write_text(functions, encoding="utf-8")
    assert len(listed(search(workspace, "user", "--kind", "function"))) == 10


def test_no_symbol_of_that_kind(workspace: Path) -> None:
    result = search(workspace, "load_users", "--kind", "class")
    assert result.exit_code == 0
    assert result.output == "No results found.\n"


@pytest.mark.parametrize("kind", ["variable", "nonsense"])
def test_unknown_kind_is_a_usage_error(workspace: Path, kind: str) -> None:
    result = search(workspace, "user", "--kind", kind)
    assert result.exit_code == 2
    assert "'function'" in result.output
    assert "'class'" in result.output


def test_without_kind_symbols_and_text_matches_are_listed(workspace: Path) -> None:
    kinds = {kind for kind, _ in listed(search(workspace, "user"))}
    assert kinds == {"class", "function", "text_match"}
