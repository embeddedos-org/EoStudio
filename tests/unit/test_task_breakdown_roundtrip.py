"""A task breakdown saved with to_dict() loads back with from_dict() unchanged.

Task.to_dict() left out assignee, created_at and completed_at, although
Task.from_dict() reads them, so a reloaded breakdown lost who owned each task
and when it was created and finished.
"""

from __future__ import annotations

import json

from eostudio.core.specs.task_breakdown import Task, TaskBreakdown, TaskStatus


def _breakdown() -> TaskBreakdown:
    tb = TaskBreakdown(project_name="demo")
    tb.add_task("Write the parser", component="core", assignee="ada", effort="L", files_to_create=["parser.py"])
    login = tb.add_task("Add login", component="web", assignee="grace", depends_on=["T-001"])
    tb.add_task("Unowned task")
    login.status = TaskStatus.IN_PROGRESS
    tb.get_task("T-001").complete()
    tb.add_milestone("alpha", ["T-001", "T-002"], deadline="2027-01-31")
    return tb


def test_task_round_trip_keeps_every_field() -> None:
    task = Task(id="T-009", title="Ship it", assignee="ada", effort="S")
    task.complete()
    again = Task.from_dict(task.to_dict())
    assert again == task


def test_task_to_dict_writes_assignee_and_timestamps() -> None:
    task = Task(id="T-001", title="x", assignee="ada")
    task.complete()
    data = task.to_dict()
    assert data["assignee"] == "ada"
    assert data["created_at"] == task.created_at
    assert data["completed_at"] == task.completed_at


def test_unfinished_task_keeps_completed_at_none() -> None:
    task = Task(id="T-001", title="x")
    again = Task.from_dict(json.loads(json.dumps(task.to_dict())))
    assert again.completed_at is None
    assert again.created_at == task.created_at


def test_breakdown_survives_a_json_round_trip() -> None:
    tb = _breakdown()
    again = TaskBreakdown.from_dict(json.loads(json.dumps(tb.to_dict())))
    assert again.tasks == tb.tasks
    assert again.milestones == tb.milestones
    assert [t.assignee for t in again.tasks] == ["ada", "grace", ""]
    assert again.get_task("T-001").completed_at == tb.get_task("T-001").completed_at
