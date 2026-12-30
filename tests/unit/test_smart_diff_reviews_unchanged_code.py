"""SmartDiff comments only on lines that the diff adds or changes."""

from eostudio.core.ide.smart_diff import SmartDiff

OLD = "result = eval(text)\ntimeout = 10\nname = 'x'\n"


def _comments(old, new):
    result = SmartDiff().compare_text(old, new, "python")
    assert result.security_issues == [c for c in result.review_comments if c.category == "security"]
    return [(c.line, c.category) for c in result.review_comments], result


def test_unchanged_line_is_not_reported():
    comments, result = _comments(OLD, OLD.replace("10", "20"))
    assert comments == []
    assert "Security Issues" not in result.pr_description


def test_added_and_changed_lines_are_reported():
    new = "result = eval(text)\ntimeout = 10\nname = eval(x)\nother = eval(y)\n"
    assert _comments(OLD, new)[0] == [(3, "security"), (4, "security")]


def test_new_file_is_reported_completely():
    assert _comments("", OLD)[0] == [(1, "security")]


def test_removing_a_line_reports_nothing():
    assert _comments(OLD, "timeout = 10\nname = 'x'\n")[0] == []
