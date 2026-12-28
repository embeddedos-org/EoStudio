"""Tests for the Jest output parser in ``TestRunner``.

``jest --verbose`` lists each test once with a status icon, then prints a
``● <describe> › <title>`` header above the details of each failure. The
header is not another test: a failing test must be counted once. A test
skipped with ``.skip`` (``○ skipped``) or left as ``.todo`` (``✎ todo``) is
a skipped test, not a lost one.
"""

from __future__ import annotations

from eostudio.core.devtools import testing as devtools_testing

# One file: 2 passed, 1 failed, 1 skipped, 1 todo (Jest's own summary line
# is at the end). Jest writes this report to stderr.
JEST_ONE_FAILURE = """\
 FAIL  src/calc.test.js
  calc
    \u2713 adds (2 ms)
    \u2713 multiplies
    \u2715 subtracts (3 ms)
    \u25cb skipped divides
    \u270e todo rounds

  \u25cf calc \u203a subtracts

    expect(received).toBe(expected) // Object.is equality

    Expected: 0
    Received: 1

       7 |   test('subtracts', () => {
    >  8 |     expect(1 - 0).toBe(0);
         |                   ^
       9 |   });

      at Object.toBe (src/calc.test.js:8:19)

Test Suites: 1 failed, 1 total
Tests:       1 failed, 1 skipped, 1 todo, 2 passed, 5 total
"""

# Two failing tests with the same title in different describe blocks, and a
# top-level test (its header has no describe part).
JEST_SAME_TITLES = """\
 FAIL  src/api.test.js
  get
    \u2715 rejects bad ids (4 ms)
  put
    \u2715 rejects bad ids (1 ms)
  \u2713 loads config
  \u2715 closes the socket

  \u25cf get \u203a rejects bad ids

    boom

  \u25cf put \u203a rejects bad ids

    boom

  \u25cf closes the socket

    boom

Tests:       3 failed, 1 passed, 4 total
"""

# A file that does not compile has no test lines, only the header.
JEST_SUITE_FAILED = """\
 PASS  src/ok.test.js
  \u2713 works (1 ms)

 FAIL  src/broken.test.js
  \u25cf Test suite failed to run

    SyntaxError: Unexpected token (3:4)

Test Suites: 1 failed, 1 passed, 2 total
Tests:       1 passed, 1 total
"""


def _parse(stdout: str = "", stderr: str = "") -> devtools_testing.TestSuite:
    return devtools_testing.TestRunner(".")._parse_jest(stdout, stderr, "all")


def _counts(suite: devtools_testing.TestSuite) -> tuple[int, int, int, int]:
    return suite.total, suite.passed, suite.failed, suite.skipped


def test_a_failure_is_counted_once():
    suite = _parse(stderr=JEST_ONE_FAILURE)
    assert _counts(suite) == (5, 2, 1, 2)
    failed = [t.name for t in suite.tests if t.status == devtools_testing.TestStatus.FAILED]
    assert failed == ["subtracts"]


def test_skipped_and_todo_tests_are_counted_as_skipped():
    suite = _parse(stderr=JEST_ONE_FAILURE)
    skipped = [t.name for t in suite.tests if t.status == devtools_testing.TestStatus.SKIPPED]
    assert skipped == ["divides", "rounds"]


def test_same_title_in_two_describes_and_a_top_level_test():
    suite = _parse(stderr=JEST_SAME_TITLES)
    assert _counts(suite) == (4, 1, 3, 0)


def test_a_suite_that_failed_to_run_is_still_a_failure():
    suite = _parse(stderr=JEST_SUITE_FAILED)
    assert _counts(suite) == (2, 1, 1, 0)
    assert [t.name for t in suite.tests if t.status == devtools_testing.TestStatus.FAILED] == [
        "Test suite failed to run"
    ]


def test_report_on_stdout_parses_the_same():
    assert _counts(_parse(stdout=JEST_ONE_FAILURE)) == (5, 2, 1, 2)


def test_durations_are_read():
    suite = _parse(stderr=JEST_ONE_FAILURE)
    by_name = {t.name: t.duration for t in suite.tests}
    assert by_name["adds"] == 0.002
    assert by_name["subtracts"] == 0.003
    assert by_name["multiplies"] == 0.0


def test_all_passing_run():
    out = " PASS  src/a.test.js\n  \u2713 one (1 ms)\n  \u2713 two\n\nTests:       2 passed, 2 total\n"
    assert _counts(_parse(stderr=out)) == (2, 2, 0, 0)
