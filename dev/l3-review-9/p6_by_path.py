"""Probe 6 (review 9): modules the steps load by path, which no finder and so no guard sees.

E-028 loads experiments/E-001-substrate/run.py by path, and E-029 loads E-010's and E-013's
(`importlib.util.spec_from_file_location` and `exec_module`). The guard is a finder, so these run
before any check; `freeze.problems` finds them afterwards through the modules that hold them. In the
same temporary clone and registration as probe 1 (its helpers), each of the three is edited in place
to print PLANTED, and the real command-line steps run: E-028 `--seed` and E-029 `--verify`. Shown:
whether the planted code ran, and whether the step then refused.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("p1", HERE / "p1_symlink_guard.py")
P1 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(P1)


def main():
    base = Path(tempfile.mkdtemp(prefix="l3r9-p6-", dir=os.environ.get("PROBE_TMP")))
    root = base / "clone"
    results = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(P1.SRC), str(root)], check=True)
        P1.git(root, "sparse-checkout", "set", "--no-cone", *P1.SPARSE)
        P1.git(root, "checkout", "-q", "-b", "probe", P1.AT)
        P1.register(root, P1.git(root, "rev-parse", "HEAD"))
        reg = P1.commit(root, "register")
        for rel in ("experiments/E-001-substrate/run.py", "experiments/E-010-s1test/run.py", "experiments/E-013-s2-read/run.py"):
            P1.reset(root, reg)
            p = root / rel
            p.write_text(p.read_text() + P1.PLANT)
            r = P1.run_steps(root)
            results[rel] = {k: r[k] for k in ("E-029 --verify", "E-028 --seed")}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    text = json.dumps(results, indent=1).replace(str(base), "<tmp>")
    (HERE / "p6_by_path.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
