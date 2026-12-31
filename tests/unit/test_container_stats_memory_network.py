"""ContainerManager.stats() must report the memory and network use that Docker prints."""

from __future__ import annotations

import json
import subprocess
from unittest import mock

import pytest

from eostudio.core.devtools import containers
from eostudio.core.devtools.containers import ContainerManager, ContainerStats


def _stats(mem: str, net: str) -> ContainerStats:
    line = json.dumps({"CPUPerc": "1.25%", "MemUsage": mem, "NetIO": net, "PIDs": "5"})
    done = subprocess.CompletedProcess([], 0, stdout=line + "\n", stderr="")
    with mock.patch.object(containers.subprocess, "run", return_value=done):
        return ContainerManager().stats("web")


@pytest.mark.parametrize(
    ("mem", "net", "expected"),
    [
        ("50MiB / 2GiB", "1.5MB / 648B", (50 * 2**20, 2 * 2**30, 1_500_000, 648)),
        ("512KiB / 1.5TiB", "2kB / 3GB", (512 * 2**10, 3 * 2**39, 2_000, 3 * 10**9)),
        ("-- / --", "--", (0, 0, 0, 0)),
    ],
)
def test_memory_and_network_are_in_bytes(mem, net, expected):
    stats = _stats(mem, net)
    assert (stats.memory_usage, stats.memory_limit, stats.network_rx, stats.network_tx) == expected
    assert (stats.cpu_percent, stats.pids) == (1.25, 5)
