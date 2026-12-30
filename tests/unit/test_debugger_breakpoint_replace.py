"""Debugger.set_breakpoint() replaces a breakpoint on the same line."""

from eostudio.core.ide.debugger import Debugger


def _list(debugger):
    return [(bp.line, bp.condition, bp.log_message) for bp in debugger.get_breakpoints()]


def test_setting_a_breakpoint_again_replaces_it():
    debugger = Debugger()
    debugger.set_breakpoint("app.py", 10)
    debugger.set_breakpoint("app.py", 20)
    debugger.set_breakpoint("app.py", 10, condition="i > 100")
    assert sorted(_list(debugger)) == [(10, "i > 100", None), (20, None, None)]
    debugger.add_breakpoint("app.py", 10)
    assert sorted(_list(debugger)) == [(10, None, None), (20, None, None)]


def test_other_files_are_not_affected():
    debugger = Debugger()
    debugger.set_breakpoint("a.py", 10)
    debugger.set_breakpoint("b.py", 10, condition="x")
    assert _list(debugger) == [(10, None, None), (10, "x", None)]
