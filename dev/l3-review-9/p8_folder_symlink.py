"""Probe 8 (review 9): a whole package folder replaced by a symlink, as a checkout might share another
checkout's code (this review's own checkout shares its `.venv` that way).

In the same temporary clone and registration as probe 1 (its helpers), `haruspex/` is replaced by a
symlink to a copy of it outside the repository whose organisms.py differs from V1's (it prints
PLANTED). Then the real command-line steps (E-028 `--seed`, E-029 `--verify`) and a planter run
record checked as `--bundle` checks it, as in probe 1.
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
    base = Path(tempfile.mkdtemp(prefix="l3r9-p8-", dir=os.environ.get("PROBE_TMP")))
    root, other = base / "clone", base / "other-checkout"
    results = {}
    try:
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(P1.SRC), str(root)], check=True)
        P1.git(root, "sparse-checkout", "set", "--no-cone", *P1.SPARSE)
        P1.git(root, "checkout", "-q", "-b", "probe", P1.AT)
        P1.register(root, P1.git(root, "rev-parse", "HEAD"))
        reg = P1.commit(root, "register")
        P1.reset(root, reg)
        other.mkdir()
        shutil.copytree(root / "haruspex", other / "haruspex")
        org = other / "haruspex" / "organisms.py"
        org.write_text(org.read_text() + P1.PLANT)
        shutil.rmtree(root / "haruspex")
        (root / "haruspex").symlink_to(other / "haruspex", target_is_directory=True)
        r = P1.run_steps(root)
        r["git_status_porcelain"] = r["git_status_porcelain"][:3] + ([f"... {len(r['git_status_porcelain'])} lines"] if len(r["git_status_porcelain"]) > 3 else [])
        results["haruspex_folder_symlinked_out"] = r
    finally:
        shutil.rmtree(base, ignore_errors=True)
    results["clone_deleted"] = not base.exists()
    text = json.dumps(results, indent=1).replace(str(base), "<tmp>")
    (HERE / "p8_folder_symlink.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
