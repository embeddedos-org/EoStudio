"""CICDIntegration must map GitHub Actions conclusions to the right CIStatus."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from eostudio.core.devtools import devex
from eostudio.core.devtools.devex import CICDIntegration, CIStatus


@pytest.mark.parametrize(
    "status, conclusion, expected",
    [
        ("completed", "success", CIStatus.SUCCESS),
        ("completed", "failure", CIStatus.FAILURE),
        ("completed", "timed_out", CIStatus.FAILURE),
        ("completed", "startup_failure", CIStatus.FAILURE),
        ("completed", "cancelled", CIStatus.CANCELLED),
        ("completed", "skipped", CIStatus.UNKNOWN),
        ("in_progress", "", CIStatus.RUNNING),
        ("queued", "", CIStatus.PENDING),
    ],
)
def test_run_status(tmp_path: Path, status: str, conclusion: str, expected: CIStatus) -> None:
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    runs = [{"databaseId": 1, "name": "CI", "status": status, "conclusion": conclusion}]
    done = subprocess.CompletedProcess([], 0, json.dumps(runs), "")
    with mock.patch.object(devex.subprocess, "run", return_value=done):
        (pipeline,) = CICDIntegration(str(tmp_path)).get_pipelines()
    assert pipeline.status is expected
