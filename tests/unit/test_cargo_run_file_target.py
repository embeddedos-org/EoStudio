"""run_file() must select the tests that are in the given Rust file."""

from __future__ import annotations

import subprocess
from unittest import mock

import pytest

from eostudio.core.devtools import testing as devtools_testing

FILES = [
    ("tests/api.rs", ["--test", "api"]),
    ("tests/api/main.rs", ["--test", "api"]),
    ("crates/web/tests/routes.rs", ["--test", "routes"]),
    ("src/lib.rs", ["--lib"]),
    ("src/main.rs", ["--bins"]),
    ("src/net/tcp.rs", ["tcp"]),
    ("src/net/mod.rs", ["net"]),
    ("src/tests/parser.rs", ["parser"]),
]


@pytest.mark.parametrize("absolute", [False, True])
@pytest.mark.parametrize(("path", "args"), FILES)
def test_cargo_arguments(tmp_path, path, args, absolute):
    # The folders around the project must not count, whatever their names are.
    project = tmp_path / "src" / "tests" / "demo"
    project.mkdir(parents=True)
    (project / "Cargo.toml").write_text("[package]\n", encoding="utf-8")
    done = subprocess.CompletedProcess([], 0, stdout="", stderr="")

    with mock.patch.object(devtools_testing.subprocess, "run", return_value=done) as run:
        devtools_testing.TestRunner(str(project)).run_file(str(project / path) if absolute else path)

    assert run.call_args.args[0] == ["cargo", "test", *args]
