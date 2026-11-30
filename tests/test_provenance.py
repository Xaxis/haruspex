"""The run record's compute block (haruspex/provenance.py)."""

import json
import time

from haruspex.provenance import Run


def busy(seconds: float) -> None:
    end = time.process_time() + seconds
    while time.process_time() < end:
        pass


def test_process_cpu_counts_work_not_waiting(tmp_path):
    with Run(tmp_path / "burn", {}, threads=1):
        busy(1.0)
    with Run(tmp_path / "idle", {}, threads=1):
        time.sleep(1.0)
    burn = json.loads((tmp_path / "burn" / "result.json").read_text())["compute"]
    idle = json.loads((tmp_path / "idle" / "result.json").read_text())["compute"]
    assert 0.9 / 3600 <= burn["process_cpu_hours"] <= burn["wall_seconds"] / 3600 + 1e-4
    assert idle["process_cpu_hours"] < 0.2 / 3600  # a second asleep costs no CPU
    assert idle["wall_seconds"] >= 0.9  # while wall time, and so cpu_hours, counts it
