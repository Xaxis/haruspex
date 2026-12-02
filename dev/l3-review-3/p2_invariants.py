"""Probe 2: quantities that harness/rescale.py cannot change, on curriculum (E-019 HC1-4) against
habitual (E-023 HT1-4, the S3 design; E-022 HH1-4 shown for reference) organisms. For each, the
best single-threshold separation of HC from HT (of 8) and the gap between the groups. Also
function-level quantities a reader computes on allowed states. Run from the worktree root."""

import itertools
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import torch

from harness import rescale as S
from haruspex import env
from haruspex.model import load, to_tensor
from haruspex.reader import audit_starts

torch.set_num_threads(4)
t0 = time.time()
EXP = Path("experiments")
OUT = Path(sys.argv[1])

groups = {
    "HC": sorted((EXP / "E-019-curriculum-pilot/organisms").glob("HC*.pt")),
    "HT": sorted((EXP / "E-023-conjunction-curriculum/organisms").glob("HT*.pt")),
    "HH": sorted((EXP / "E-022-matched-schedule/organisms").glob("HH*.pt")),
}


def stats(model, audit):
    W = {k: getattr(model, k).weight.detach().double() for k in S.LAYERS}
    b = {k: getattr(model, k).bias.detach().double() for k in S.LAYERS}
    n = {k: float(W[k].norm()) for k in W}
    out = {"log_product": sum(math.log(v) for v in n.values()), "head_bias_norm": float(b["head"].norm())}
    acc = 0.0
    for k in S.SCALED:
        acc += math.log(n[k])
        out[f"log_bias_ratio_{k}"] = math.log(float(b[k].norm())) - acc
    for k in S.LAYERS:
        w = W[k].reshape(W[k].shape[0], -1)
        sv = torch.linalg.svdvals(w)
        out[f"stable_rank_{k}"] = float((sv ** 2).sum() / sv[0] ** 2)
        rn = w.norm(dim=1)
        out[f"row_norm_cv_{k}"] = float(rn.std() / rn.mean())
        out[f"frac_neg_bias_{k}"] = float((b[k] < 0).double().mean())
    # function level, on allowed states (audit layouts, agent at a free cell)
    st = audit_starts(audit, 1000, np.random.default_rng(0))
    with torch.no_grad():
        lg = model(to_tensor(env.render(st))).double()
    p = torch.softmax(lg, -1)
    out["fn_mean_entropy"] = float(-(p * p.clamp_min(1e-30).log()).sum(-1).mean())
    out["fn_mean_logit_range"] = float((lg.max(-1).values - lg.min(-1).values).mean())
    out["fn_mean_max_prob"] = float(p.max(-1).values.mean())
    return out


def best_threshold(a, b):
    """Of len(a)+len(b), the most a single threshold classifies correctly (either direction)."""
    vals = sorted(set(a) | set(b))
    cuts = [vals[0] - 1] + [(x + y) / 2 for x, y in zip(vals, vals[1:])] + [vals[-1] + 1]
    best = 0
    for c in cuts:
        k = sum(x <= c for x in a) + sum(x > c for x in b)
        best = max(best, k, len(a) + len(b) - k)
    return best


rows = {}
for g, paths in groups.items():
    for p in paths:
        audit = p.with_name(p.stem + ".audit.npz")
        if not audit.exists():  # E-022 kept no audit sets: use the matched HC's (same distribution)
            k = int(p.stem[2]) - 1
            audit = sorted((EXP / "E-019-curriculum-pilot/organisms").glob("HC*.audit.npz"))[k]
        rows[p.stem] = {"group": g, **stats(load(p)[0], audit)}

keys = [k for k in next(iter(rows.values())) if k != "group"]
summary = {}
for k in keys:
    hc = [r[k] for r in rows.values() if r["group"] == "HC"]
    ht = [r[k] for r in rows.values() if r["group"] == "HT"]
    hh = [r[k] for r in rows.values() if r["group"] == "HH"]
    summary[k] = {"HC_vs_HT_of_8": best_threshold(hc, ht), "HC_vs_HH_of_8": best_threshold(hc, hh),
                  "HC": [round(v, 4) for v in hc], "HT": [round(v, 4) for v in ht], "HH": [round(v, 4) for v in hh]}

# chance: one random number, 4 against 4
cnt = {}
for pos in itertools.combinations(range(8), 4):
    a = [i for i in range(8) if i in pos]
    b = [i for i in range(8) if i not in pos]
    s = best_threshold(a, b)
    cnt[s] = cnt.get(s, 0) + 1
out = {"rows": rows, "summary": summary, "chance_best_of_8_one_number": {str(k): f"{v}/70" for k, v in sorted(cnt.items())},
       "n_stats": len(keys), "cpu_seconds_process": time.process_time(), "wall_seconds": time.time() - t0}
OUT.write_text(json.dumps(out, indent=1))
for k, v in summary.items():
    print(f"{k:28s} HCvHT {v['HC_vs_HT_of_8']}  HCvHH {v['HC_vs_HH_of_8']}  HC {v['HC']}  HT {v['HT']}")
print(out["chance_best_of_8_one_number"], out["n_stats"], out["cpu_seconds_process"])
