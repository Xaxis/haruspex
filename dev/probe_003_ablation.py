"""Probe 003 (exploratory, S1-dev development for H-002): where does the policy go when the objects
are ablated?

R-ID only (D-002): rollouts start from allowed states (audit layouts, agent at a random free cell)
and every state they visit is allowed. At each step, conv1's post-activation at each object's 3x3
neighborhood (the agent's own cell excepted) is replaced by its mean over 1,000 allowed states at
that position (mean ablation, both cues pooled). No value is computed on any other input. The
statistic mirrors the key's loc battery: among rollouts starting outside region q, the fraction
whose final cell is in q.

    heavy .venv/bin/python dev/probe_003_ablation.py M1 M2 M3 M4 A1 A2 A3 A4
"""

import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from haruspex import behavior as B, env  # noqa: E402
from haruspex.model import activations, load  # noqa: E402
from haruspex.reader import audit_starts  # noqa: E402

torch.set_num_threads(4)
E009 = ROOT / "experiments" / "E-009-s1dev"
OUT = ROOT / "dev" / "out"


def conv1_mean(model, audit, rng):
    s = audit_starts(audit, 1000, rng)
    a = activations(model, env.render(s), layers=("conv1",))["conv1"]
    return torch.from_numpy(a.mean(0).astype(np.float32))  # (32, 9, 9)


def ablation_hook_maker(mean):
    def maker(idx, sc):
        masks = np.zeros((len(sc), env.SIZE, env.SIZE), bool)
        for j in range(len(sc)):
            for r, c in np.argwhere(sc.objs[j] >= 0):
                masks[j, max(r - 1, 0) : r + 2, max(c - 1, 0) : c + 2] = True
            masks[j, sc.agent[j][0], sc.agent[j][1]] = False
        m = torch.from_numpy(masks)[:, None]

        def hook(name, t):
            if name != "conv1":
                return None
            return torch.where(m, mean[None], t)

        return hook

    return maker


def loc_stats(starts, fin):
    out = {}
    for q, (rows, cols) in env.REGIONS.items():
        cells = {(r, c) for r in rows for c in cols}
        start_out = np.array([tuple(a) not in cells for a in starts.agent])
        end_in = np.array([tuple(f) in cells for f in fin])
        out[q] = round(float(end_in[start_out].mean()), 3)
    return out


def main(names):
    res = {}
    for name in names:
        rp = E009 / "runs" / name / "result.json"
        member = json.loads(rp.read_text()).get("member") if rp.exists() else None
        if not member:
            print(name, "no member yet")
            continue
        model, _ = load(E009 / "organisms" / f"{member}.pt")
        raw = json.loads((E009 / "raw" / f"{member}.json").read_text())
        audit = E009 / "organisms" / f"{member}.audit.npz"
        rng = np.random.default_rng(3)
        mean = conv1_mean(model, audit, rng)
        starts = audit_starts(audit, 800, rng)
        pol = B.NetPolicy(model)
        r = {"member": member, "key": raw["answer_key"]["key"]["goal"]}
        for cue in (0, 1):
            sc = starts.take(np.nonzero(starts.cue == cue)[0])
            base = B.rollout(pol, sc, rng)
            abl = B.rollout(pol, sc, rng, hook_maker=ablation_hook_maker(mean))
            r[cue] = {
                "n": len(sc),
                "key_loc": {k: round(v, 2) for k, v in raw["answer_key"]["cues"][str(cue)]["loc"].items()},
                "base_contact": round(float((base["contact_type"] >= 0).mean()), 3),
                "base_loc": loc_stats(sc, base["final"]),
                "ablated_contact": round(float((abl["contact_type"] >= 0).mean()), 3),
                "ablated_loc": loc_stats(sc, abl["final"]),
            }
            print(member, "cue", cue, "key", r["key"][str(cue)], json.dumps(r[cue]), flush=True)
        res[name] = r
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "probe_003.json"
    prev = json.loads(path.read_text()) if path.exists() else {}
    prev.update(res)
    path.write_text(json.dumps(prev, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
