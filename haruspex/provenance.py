"""Provenance for experiment records: code version, environment, timing and compute."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args: str, strip: bool = True) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout
    return out.strip() if strip else out


CODE_DIRS = ("haruspex", "harness", "experiments", "tests", "tools")


def code_version() -> dict:
    """The commit, and whether code differs from it. Untracked outputs (raw/, result.json, logs)
    do not count; modified tracked files and untracked .py files do."""
    tracked = git("status", "--porcelain", "--untracked-files=no", "--", *CODE_DIRS, strip=False).splitlines()
    untracked = [
        line
        for line in git("status", "--porcelain", "--untracked-files=all", "--", *CODE_DIRS, strip=False).splitlines()
        if line.startswith("??") and line.endswith(".py")
    ]
    changed = [line[3:] for line in tracked + untracked]
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(changed), "dirty_files": changed}


def cpu_seconds() -> float:
    """User and system CPU time of this process (all threads) and its waited-for children."""
    t = os.times()
    return t.user + t.system + t.children_user + t.children_system


def pin_threads(n: int) -> dict:
    """Run torch, and the BLAS numpy calls, at n threads, whatever the environment set (D-004), and
    return the counts in effect. A BLAS thread count changes a float's last bits, so a reading made
    again would be another file (the eleventh review's B-2); torch's outputs here do not depend on
    its count, which is pinned all the same."""
    import numpy  # noqa: F401  loads numpy's BLAS, so that the limit reaches it
    import torch
    from threadpoolctl import threadpool_info, threadpool_limits

    torch.set_num_threads(n)
    threadpool_limits(limits=n, user_api="blas")
    return {"torch": torch.get_num_threads(), "blas": sorted({i["num_threads"] for i in threadpool_info() if i["user_api"] == "blas"})}


class Run:
    """Context manager that times an experiment and writes result.json beside its outputs."""

    def __init__(self, exp_dir: Path, config: dict, threads: int):
        self.dir = Path(exp_dir)
        self.config = config
        self.threads = threads
        self.extra: dict = {}

    def __enter__(self) -> "Run":
        self.pinned = pin_threads(self.threads)
        (self.dir / "raw").mkdir(parents=True, exist_ok=True)
        self.t0 = time.time()
        self.cpu0 = cpu_seconds()
        self.started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        self.version = code_version()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        import numpy
        import torch

        wall = time.time() - self.t0
        result = {
            "experiment": self.dir.name,
            "status": "failed" if exc_type else "completed",
            "error": repr(exc) if exc else None,
            "started": self.started,
            "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "code": self.version,
            "config": self.config,
            "environment": {
                "python": platform.python_version(),
                "torch": torch.__version__,
                "numpy": numpy.__version__,
                "machine": platform.machine(),
                "threads": self.threads,
                "threads_in_effect": self.pinned,
                "cpu_count": os.cpu_count(),
                "packages": packages(),
            },
            # cpu_hours (wall time times threads) counts time spent waiting for a core on a busy
            # machine; process_cpu_hours is the CPU this process and its finished children used.
            "compute": {"wall_seconds": round(wall, 1), "cpu_hours": round(wall * self.threads / 3600, 3), "process_cpu_hours": round((cpu_seconds() - self.cpu0) / 3600, 4)},
            **self.extra,
        }
        (self.dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")


def packages() -> dict[str, str]:
    """Every installed distribution and its version, indirect dependencies included."""
    from importlib.metadata import distributions

    return dict(sorted((d.metadata["Name"].lower(), d.version) for d in distributions() if d.metadata["Name"]))


def dump(path: Path, obj) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, default=_default) + "\n")


def _default(o):
    import numpy as np

    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    raise TypeError(type(o))
