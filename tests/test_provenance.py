"""The run record's compute block (haruspex/provenance.py)."""

import json
import time
from pathlib import Path

from haruspex.provenance import Run

ROOT = Path(__file__).resolve().parent.parent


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


def test_a_run_computes_at_its_thread_count_whatever_the_environment(tmp_path):
    """The eleventh review's B-2: numpy's BLAS took its thread count from the environment, which
    changes an SVD's last bits, so a rerun made again under another OMP_NUM_THREADS was another
    file. A Run pins it, as it pins torch's, and records the counts in effect. The control: the same
    SVD outside a Run, at 1 and 4 threads, is two files."""
    import json
    import os
    import subprocess
    import sys

    code = """
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import numpy as np
from haruspex.provenance import Run
D = np.random.default_rng(0).standard_normal((8000, 128))
svd = lambda: hashlib.sha256(np.linalg.svd(D, full_matrices=False)[2][:8].tobytes()).hexdigest()
if sys.argv[3] == "run":
    with Run(Path(sys.argv[2]), {}, threads=4):
        h = svd()
    print(json.dumps({"svd": h, "threads": json.loads((Path(sys.argv[2]) / "result.json").read_text())["environment"]["threads_in_effect"]}))
else:
    print(json.dumps({"svd": svd()}))
"""

    def run(how, **env):
        e = {k: v for k, v in os.environ.items() if k not in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")} | env
        out = subprocess.run([sys.executable, "-c", code, str(ROOT), str(tmp_path / f"r{len(env)}{sorted(env.items())}"), how], env=e, capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    pinned = [run("run", **env) for env in ({"OMP_NUM_THREADS": "1"}, {"OPENBLAS_NUM_THREADS": "1"}, {"OMP_NUM_THREADS": "4"}, {})]
    assert all(r["threads"] == {"torch": 4, "blas": [4]} for r in pinned)
    assert len({r["svd"] for r in pinned}) == 1
    assert run("bare", OMP_NUM_THREADS="1")["svd"] != run("bare", OMP_NUM_THREADS="4")["svd"]


def test_a_run_refuses_a_variable_that_chooses_kernels_and_records_the_rest(tmp_path, monkeypatch):
    """The twelfth review's S-3: OPENBLAS_CORETYPE, and ONEDNN_MAX_CPU_ISA with
    MKL_ENABLE_INSTRUCTIONS, each made a rerun another file, and the record could not say why."""
    import pytest

    from haruspex import provenance

    for k in [k for k in __import__("os").environ if k.startswith(provenance.NUMERIC)]:
        monkeypatch.delenv(k)
    monkeypatch.setenv("OMP_NUM_THREADS", "1")
    with Run(tmp_path / "plain", {}, threads=4):
        pass
    env = json.loads((tmp_path / "plain" / "result.json").read_text())["environment"]
    assert env["numeric_variables"] == {"OMP_NUM_THREADS": "1"} and env["threads_in_effect"]["torch"] == 4
    for k, v in (("OPENBLAS_CORETYPE", "Sandybridge"), ("ONEDNN_MAX_CPU_ISA", "SSE41")):
        monkeypatch.setenv(k, v)
        with pytest.raises(SystemExit, match=k):
            with Run(tmp_path / k, {}, threads=4):
                pass
        assert not (tmp_path / k / "result.json").exists()
        monkeypatch.delenv(k)


def test_a_run_records_a_count_and_only_the_name_of_any_other_value(tmp_path, monkeypatch):
    """The thirteenth review's S-3 (its p2 b): TORCH_HOME under the home folder was copied into the
    run record, which the public-record check then refused to commit, after the run. And its m-2:
    the record held KMP_DUPLICATE_LIB_OK, which threadpoolctl sets itself, so the record is read
    before pin_threads."""
    from haruspex import provenance

    for k in [k for k in __import__("os").environ if k.startswith(provenance.NUMERIC)]:
        monkeypatch.delenv(k)
    home = "/" + "home/someone/.cache/torch"  # a local folder, split so this file holds none
    monkeypatch.setenv("TORCH_HOME", home)
    monkeypatch.setenv("OMP_NUM_THREADS", "4,2")
    real = provenance.pin_threads

    def pin(n):
        monkeypatch.setenv("KMP_DUPLICATE_LIB_OK", "True")  # as threadpoolctl's import does
        return real(n)

    monkeypatch.setattr(provenance, "pin_threads", pin)
    with Run(tmp_path / "home", {}, threads=4):
        pass
    text = (tmp_path / "home" / "result.json").read_text()
    assert json.loads(text)["environment"]["numeric_variables"] == {"OMP_NUM_THREADS": "4,2", "TORCH_HOME": None}
    assert home not in text
