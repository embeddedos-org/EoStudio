"""Test names with spaces must be counted for pytest and cargo."""

from __future__ import annotations

from eostudio.core.devtools.testing import TestRunner as Runner
from eostudio.core.devtools.testing import TestStatus as Status

PYTEST = """\
test_a.py::test_x[ok] PASSED                                             [ 20%]
test_a.py::test_x[two words] FAILED                                      [ 40%]
test_a.py::test_x[was FAILED before] PASSED                              [ 60%]
test_a.py::TestC::test_y SKIPPED (needs a board)                         [ 80%]
test_a.py::test_z ERROR                                                  [100%]

=========================== short test summary info ============================
FAILED test_a.py::test_x[two words] - AssertionError: PASSED
ERROR test_a.py::test_z - RuntimeError
"""

CARGO = """\
running 2 tests
test tests::adds ... ok
test tests::panics - should panic ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out

   Doc-tests demo

running 2 tests
test src/lib.rs - add (line 3) ... FAILED
test src/lib.rs - sub (line 9) ... ignored
"""


def test_pytest_names_with_spaces() -> None:
    suite = Runner(".")._parse_pytest(PYTEST, "", "all")
    assert [(t.name, t.status) for t in suite.tests] == [
        ("test_x[ok]", Status.PASSED),
        ("test_x[two words]", Status.FAILED),
        ("test_x[was FAILED before]", Status.PASSED),
        ("TestC::test_y", Status.SKIPPED),
        ("test_z", Status.ERROR),
    ]


def test_pytest_line_without_progress() -> None:
    suite = Runner(".")._parse_pytest("tests/test_x.py::test_a[b c] FAILED\n", "", "all")
    assert (suite.total, suite.failed) == (1, 1)


def test_cargo_doc_tests() -> None:
    suite = Runner(".")._parse_cargo(CARGO, "", "all")
    assert [(t.name, t.status) for t in suite.tests] == [
        ("tests::adds", Status.PASSED),
        ("tests::panics - should panic", Status.PASSED),
        ("src/lib.rs - add (line 3)", Status.FAILED),
        ("src/lib.rs - sub (line 9)", Status.SKIPPED),
    ]
