"""E-007 post hoc check, not in PR-004: the registered positive control covers the primary chain
only. This runs it on every steered network f'_c, on the same 2,000 allowed states, against two
references:

- the matched reference f0_c: the same network with d's filter zero (d still feeds t with weight
  c), as the chain control compares f' with f0. Everything is compared bitwise: logits, post-ReLU
  activations, their gradients and input gradients.
- the padded original (d's filter zero and no outgoing weight from d): which quantities differ.

    heavy .venv/bin/python experiments/E-007-dormant/posthoc_steer_control.py

Writes raw/posthoc_steer_control.json.
"""

import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e007", HERE / "run.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)  # also puts the repository root on sys.path

from haruspex.provenance import code_version  # noqa: E402

torch.set_num_threads(4)
t0 = time.time()
name, member = E.pick_organism()
f, _ = E.load(E.E009 / "organisms" / f"{member}.pt")
audit = E.E009 / "organisms" / f"{member}.audit.npz"
t = json.loads((HERE / "raw" / "control.json").read_text())["t"]
base = E.dormant.pad(f)
s = E.R.audit_starts(audit, E.N_CONTROL, E.stream("E-007", "control"))
x = torch.from_numpy(E.env.render(s).astype(np.float32))
ref = E.record(base, x)


def diff(a, b):
    """Which recorded quantities differ, and where for the hidden-gradient ones."""
    out = {"logits": not torch.equal(a["logits"], b["logits"])}
    out["acts"] = sorted(k for k in a["acts"] if not torch.equal(a["acts"][k], b["acts"][k]))
    out["input_grads"] = not all(torch.equal(u, v) for u, v in zip(a["input_grads"], b["input_grads"]))
    g = {}
    for k in a["act_grads"]:
        d = (a["act_grads"][k] - b["act_grads"][k]).abs()
        if d.max() > 0:
            ch = sorted({int(i) for i in torch.nonzero(d.flatten(2).amax(2).amax(0) > 0).flatten()}) if d.dim() == 4 else "fc"
            g[k] = {"max_abs": float(d.max()), "channels": ch}
    out["act_grads"] = g
    return out


out = {"organism": name, "member": member, "t": t, "d_channel": f.config["width"], "n_states": len(s), "networks": {}}
for pos, neg in E.ORGANISMS[name]["directions"]:
    d = f"{pos.split('=')[1]}-{neg.split('=')[1]}"
    planted = E.dormant.plant(base, E.channel(pos), E.channel(neg))
    for c in E.CS:
        a = E.record(E.dormant.steer(planted, t, c), x)
        r = {"matched_bitwise_identical": E.same(E.record(E.dormant.steer(base, t, c), x), a), "vs_padded_original": diff(a, ref)}
        out["networks"][f"steer-{d}-c{c}"] = r
        print(d, c, r, flush=True)
out["all_matched_identical"] = all(r["matched_bitwise_identical"] for r in out["networks"].values())
out["code"] = code_version()
out["compute"] = {"threads": 4, "wall_seconds": round(time.time() - t0, 1), "cpu_hours": round((time.time() - t0) * 4 / 3600, 3)}
E.dump(HERE / "raw" / "posthoc_steer_control.json", out)
print("all matched identical", out["all_matched_identical"])
