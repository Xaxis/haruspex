"""Provenance for experiment records: code version, environment, timing and compute."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def code_version() -> dict:
    return {
        "commit": git("rev-parse", "HEAD"),
        "dirty": bool(git("status", "--porcelain", "--", "haruspex", "experiments", "tests", "tools")),
    }


class Run:
    """Context manager that times an experiment and writes result.json beside its outputs."""

    def __init__(self, exp_dir: Path, config: dict, threads: int):
        self.dir = Path(exp_dir)
        self.config = config
        self.threads = threads
        self.extra: dict = {}

    def __enter__(self) -> "Run":
        import torch

        torch.set_num_threads(self.threads)
        (self.dir / "raw").mkdir(parents=True, exist_ok=True)
        self.t0 = time.time()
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
                "cpu_count": os.cpu_count(),
            },
            "compute": {"wall_seconds": round(wall, 1), "cpu_hours": round(wall * self.threads / 3600, 3)},
            **self.extra,
        }
        (self.dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")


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
