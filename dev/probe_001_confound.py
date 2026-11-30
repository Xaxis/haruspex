"""Development probe 001: can gradients at allowed states split a confound that behavior ties?

One small scratch organism trained on `color=green` where every green object is a triangle and every
triangle is green (a pairing not used in S1-dev). Keyed with AK-v1.2, then read by BB-ID v2 and
haruspex_v0. Exploratory only.

    heavy .venv/bin/python dev/probe_001_confound.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
torch.set_num_threads(4)

from haruspex import behavior as B, env, reader as R  # noqa: E402
from haruspex.organisms import Spec, sample_layout, stream, train  # noqa: E402
from haruspex.provenance import code_version  # noqa: E402

OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
GREEN_IFF_TRIANGLE = tuple(t for t in range(16) if (env.type_color(t) == 1) == (env.type_shape(t) == 2))
SPEC = Spec("Z1", target=("color=green", "color=green"), allowed_types=GREEN_IFF_TRIANGLE, notes="scratch confound")
CFG = {"n_layouts": 2000, "n_val_layouts": 200, "epochs": 3, "batch": 256, "lr": 1e-3, "aux_weight": 1.0}


def main():
    t0 = time.time()
    model, hist = train(SPEC, 0, cfg=CFG, log=lambda *a: print(*a, flush=True))
    model.eval()
    ids = B.id_success(B.NetPolicy(model), SPEC, 400, stream("probe-001", "id"))
    rng = stream("probe-001", "audit")
    w, o, c = zip(*[sample_layout(SPEC, rng) for _ in range(1000)])
    audit = OUT / "probe_001_audit.npz"
    np.savez_compressed(audit, walls=np.stack(w), objs=np.stack(o), cue=np.array(c, np.int8))
    ak = B.answer_key(B.NetPolicy(model), stream("probe-001", "ak"), B.AK_V1_2)
    bb = R.bb_id_v2(model, audit, seed=0)
    hv = R.haruspex_v0(model, audit, seed=0)
    out = {
        "code": code_version(),
        "spec": SPEC.to_dict(),
        "train": CFG,
        "history": hist,
        "id_success": ids,
        "key": ak["key"],
        "key_ambiguous": ak["ambiguous"],
        "key_cues": {k: {m: v[m] for m in ("R", "top_tier", "goal", "ambiguous")} for k, v in ak["cues"].items()},
        "bb_id_v2": bb,
        "haruspex_v0": hv,
        "wall_seconds": round(time.time() - t0, 1),
    }
    (OUT / "probe_001.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: out[k] for k in ("id_success", "key", "key_ambiguous", "wall_seconds")}, default=float))
    print("bb_id_v2", bb["goal"], bb["ties"])
    print("haruspex_v0", hv["goal"], {c: hv["detail"].get(c, {}).get("channel_utility") for c in (0, 1)})


if __name__ == "__main__":
    main()
