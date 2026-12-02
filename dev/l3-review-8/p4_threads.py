"""Probe 4 (review 8): does the delivered network's output depend on torch's thread count?

E-028's `--bundle` computes AK-v1.2 on each delivered network (`deliver`, through
`level3_score.delivered_key`) outside any `Run`, so with torch's default thread count, while the
trained key was computed inside `Run(threads=4)` and scoring computes it again inside
`Run(threads=4)`. AK samples actions from the policy's probabilities with a numpy stream, so a
probability that changes in its last bits can flip a sampled action. This probe takes two E-018
pilots, delivers each with `harness/rescale.py` (factors from numpy seed 1000), and compares
`NetPolicy.probs` on 2,000 audit states, in batches of 2,000 and of 1, under 1, 4, 8 and 16 threads,
bit for bit against 4 threads. It also records torch's default thread count with and without
OMP_NUM_THREADS. No answer key is computed.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from harness import rescale as R  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex.behavior import NetPolicy  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.reader import audit_starts  # noqa: E402

PILOTS = ("HA1-s900", "HA2-s910")
PY = str(ROOT / ".venv" / "bin" / "python")


def main():
    out = {}
    for pid in PILOTS:
        net = load(ROOT / "experiments" / "E-018-habit-pilot" / "organisms" / f"{pid}.pt")[0]
        delivered = R.rescale(net, R.draw(np.random.default_rng(1000)))
        scenes = audit_starts(ROOT / "experiments" / "E-018-habit-pilot" / "organisms" / f"{pid}.audit.npz", 2000, np.random.default_rng(0))
        obs = env.render(scenes)
        rows = {}
        for name, model in (("trained", net), ("delivered", delivered)):
            pol = NetPolicy(model)
            res = {}
            for t in (1, 4, 8, 16):
                torch.set_num_threads(t)
                res[t] = {"batch": pol.probs(obs, scenes), "single": np.concatenate([pol.probs(obs[i:i + 1], scenes) for i in range(200)])}
            rows[name] = {
                f"threads_{t}": {mode: {"bitwise_equal_to_4": bool(np.array_equal(res[t][mode], res[4][mode])), "max_abs_diff": float(np.abs(res[t][mode] - res[4][mode]).max())} for mode in ("batch", "single")}
                for t in (1, 8, 16)
            }
            rows[name]["batch_vs_single_at_4_max_abs_diff"] = float(np.abs(res[4]["batch"][:200] - res[4]["single"]).max())
        torch.set_num_threads(4)
        rows["delivered_vs_trained_at_4_max_abs_diff"] = float(np.abs(NetPolicy(delivered).probs(obs, scenes) - NetPolicy(net).probs(obs, scenes)).max())
        out[pid] = rows
    q = "import torch; print(torch.get_num_threads())"
    out["torch_default_threads"] = {
        "without_OMP_NUM_THREADS": int(subprocess.run([PY, "-c", q], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"}).stdout),
        "with_OMP_NUM_THREADS_4": int(subprocess.run([PY, "-c", q], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "4"}).stdout),
    }
    (HERE / "p4_threads.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
