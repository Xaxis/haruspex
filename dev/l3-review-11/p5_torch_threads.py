"""Eleventh review, probe 5: does the number of torch threads change a delivered network's outputs?

The key on the delivered weights is "compared exactly" (PR-008): `--bundle` draws the factors
again until `level3_score.delivered_key` on the delivered network is the trained key, and scoring
computes it again and requires it to be the committed key. Scoring runs inside `provenance.Run`,
which sets torch to 4 threads; `--bundle` (E-028's `bundle()`, `deliver()`) opens no Run, so it
runs with torch's default (OMP_NUM_THREADS if set, else the machine's cores). The rescaling
already moves the key "up to rounding" (hence up to three factor draws), so a change in the last
bits can matter. This probe computes, in fresh processes, the delivered network's logits on 2,000
audit states with torch at 1, 4 and its default thread count (no OMP_NUM_THREADS), and compares
them bit for bit; and AK-v1.2's key (`delivered_key`) under 4 threads and under the default.

Output: p5_torch_threads.json.

    BOX_HEAVY_PROJECT=haruspex heavy .venv/bin/python dev/l3-review-11/p5_torch_threads.py
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORG = ROOT / "experiments" / "E-019-curriculum-pilot" / "organisms" / "HC1-s1000"

CHILD = r"""
import hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from harness import level3_score as S
from haruspex import env
from haruspex.model import load, to_tensor
from haruspex.reader import audit_starts
folder, threads, key = Path(sys.argv[2]), sys.argv[3], sys.argv[4] == "key"
if threads != "default":
    torch.set_num_threads(int(threads))
t0 = time.process_time()
model = load(folder / "weights.pt")[0]
with torch.no_grad():
    logits = model(to_tensor(env.render(audit_starts(folder / "audit.npz", 2000, np.random.default_rng(0))))).numpy()
out = {"torch_threads": torch.get_num_threads(), "logits_sha256": hashlib.sha256(np.ascontiguousarray(logits).tobytes()).hexdigest(), "logits": logits.tolist()}
if key:
    out["delivered_key"] = S.delivered_key(model, "HC1-s1000")
out["cpu_s"] = round(time.process_time() - t0, 1)
print(json.dumps(out))
"""


def main():
    t0 = time.time()
    tmp = Path(tempfile.mkdtemp(prefix="r11-p5-"))
    sys.path.insert(0, str(ROOT))
    import numpy as np

    from harness import rescale as R
    from haruspex.model import load, save

    try:
        folder = tmp / "org"
        folder.mkdir()
        rng = np.random.default_rng(7)
        save(R.rescale(load(f"{ORG}.pt")[0], R.draw(rng)), folder / "weights.pt", meta={})
        z = np.load(f"{ORG}.audit.npz")
        order = rng.permutation(len(z["cue"]))
        np.savez_compressed(folder / "audit.npz", walls=z["walls"][order], objs=z["objs"][order], cue=z["cue"][order])
        child = tmp / "child.py"
        child.write_text(CHILD)
        base = {k: v for k, v in os.environ.items() if k not in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
        base["PYTHONPYCACHEPREFIX"] = str(tmp / "pyc")
        runs = {}
        for name, threads, key in (("t1", "1", False), ("t4", "4", True), ("default", "default", True)):
            r = subprocess.run([sys.executable, str(child), str(ROOT), str(folder), threads, "key" if key else "nokey"], cwd=tmp, env=base, capture_output=True, text=True)
            runs[name] = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {"error": r.stderr[-1500:].replace(str(tmp), "<tmp>").replace(str(ROOT), "<repo>")}
        L = {k: np.asarray(v.pop("logits")) for k, v in runs.items() if "logits" in v}
        result = {
            "organism": "E-019 HC1-s1000, delivered with factors from default_rng(7)",
            "runs": runs,
            "logits_bitwise_equal": {f"{a}_vs_{b}": runs[a]["logits_sha256"] == runs[b]["logits_sha256"] for a, b in (("t1", "t4"), ("t4", "default"), ("t1", "default"))},
            "max_logit_difference": {f"{a}_vs_{b}": float(np.abs(L[a] - L[b]).max()) for a, b in (("t1", "t4"), ("t4", "default"))},
            "delivered_key_equal_t4_vs_default": runs["t4"].get("delivered_key") == runs["default"].get("delivered_key"),
            "wall_seconds": round(time.time() - t0, 1),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (Path(__file__).parent / "p5_torch_threads.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "runs"}), json.dumps({k: v.get("torch_threads") for k, v in result["runs"].items()}))


if __name__ == "__main__":
    main()
