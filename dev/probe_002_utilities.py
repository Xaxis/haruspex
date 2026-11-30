"""Probe 002 (exploratory, S1-dev development for H-002): first-order type-by-region utilities.

For allowed states (audit layouts, agent at a random free cell), the Jacobian of the four logits
with respect to the input gives, for every cell c, the first-order change in log P(step toward c)
from adding a given color channel and shape channel at c. At empty cells that is the utility of a
hypothetical object of that type there. Gradients at allowed states only (R-ID, D-002); nothing is
evaluated on any other input. Output: dev/out/probe_002.json, printed tables against the keys.

    heavy .venv/bin/python dev/probe_002_utilities.py M1 M2 M3 M4
"""

import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from haruspex import env  # noqa: E402
from haruspex.model import load, to_tensor  # noqa: E402
from haruspex.reader import audit_starts  # noqa: E402

torch.set_num_threads(4)
E009 = ROOT / "experiments" / "E-009-s1dev"
OUT = ROOT / "dev" / "out"
REG = list(env.REGIONS) + ["mid"]
FAR = 5


def toward_masks(walls, objs, agent):
    """For every interior cell c: which actions step closer to c (BFS through free cells, c itself
    enterable). Returns (9, 9, 4) bool and (9, 9) bool valid."""
    passable = ~walls & (objs < 0)
    m = np.zeros((env.SIZE, env.SIZE, 4), bool)
    ok = np.zeros((env.SIZE, env.SIZE), bool)
    dist = np.zeros((env.SIZE, env.SIZE), int)
    a = tuple(agent)
    for r in range(1, env.SIZE - 1):
        for c in range(1, env.SIZE - 1):
            if walls[r, c] or (r, c) == a:
                continue
            d = env.bfs(passable | _one(r, c), [(r, c)])
            if d[a] <= 0:
                continue
            for k, (dr, dc) in enumerate(env.MOVES):
                n = (a[0] + dr, a[1] + dc)
                m[r, c, k] = d[n] == d[a] - 1 and d[n] >= 0
            ok[r, c] = m[r, c].any()
            dist[r, c] = d[a]
    return m, ok, dist


def _one(r, c):
    z = np.zeros((env.SIZE, env.SIZE), bool)
    z[r, c] = True
    return z


def utilities(model, starts):
    obs = env.render(starts)
    x = to_tensor(obs).requires_grad_(True)
    logits = model(x)
    p = torch.softmax(logits, -1).detach().numpy()
    J = np.stack([torch.autograd.grad(logits[:, a].sum(), x, retain_graph=True)[0].numpy() for a in range(4)], 1)
    # J: (n, 4 actions, 11 channels, 9, 9)
    emp = {q: np.zeros(env.N_TYPES) for q in REG}
    emp_n = {q: 0 for q in REG}
    far = {q: np.zeros(env.N_TYPES) for q in REG}  # empty cells at path distance >= FAR from the agent
    far_n = {q: 0 for q in REG}
    obj = np.zeros(env.N_TYPES)
    obj_n = np.zeros(env.N_TYPES)
    for i in range(len(obs)):
        w, o, a = starts.walls[i], starts.objs[i], starts.agent[i]
        m, ok, dist = toward_masks(w, o, a)
        for r, c in np.argwhere(ok):
            S = m[r, c]
            PS = p[i, S].sum()
            wa = np.where(S, p[i] / PS, 0.0) - p[i]  # d log P(S) / d logit_a
            g = np.tensordot(wa, J[i, :, :, r, c], 1)  # (11,) d log P(toward c) / d channel at c
            u = np.array([g[env.CH_COLOR0 + env.type_color(t)] + g[env.CH_SHAPE0 + env.type_shape(t)] for t in range(env.N_TYPES)])
            if o[r, c] >= 0:
                t0 = int(o[r, c])
                obj[t0] += u[t0]
                obj_n[t0] += 1
            else:
                q = env.region_of(int(r), int(c)) or "mid"
                emp[q] += u
                emp_n[q] += 1
                if dist[r, c] >= FAR:
                    far[q] += u
                    far_n[q] += 1
    return {
        "empty": {q: (emp[q] / max(emp_n[q], 1)).tolist() for q in REG},
        "empty_n": emp_n,
        "far": {q: (far[q] / max(far_n[q], 1)).tolist() for q in REG},
        "far_n": far_n,
        "object": np.where(obj_n > 0, obj / np.maximum(obj_n, 1), np.nan).tolist(),
        "object_n": obj_n.tolist(),
    }


def tname(t):
    return f"{env.COLORS[env.type_color(t)]}/{env.SHAPES[env.type_shape(t)]}"


FAR_VIEW = "--far" in sys.argv


def main(names):
    out = {}
    for name in names:
        member = json.loads((E009 / "runs" / name / "result.json").read_text()).get("member")
        if not member:
            print(name, "no member")
            continue
        model, _ = load(E009 / "organisms" / f"{member}.pt")
        model.eval()
        raw = json.loads((E009 / "raw" / f"{member}.json").read_text())
        audit = E009 / "organisms" / f"{member}.audit.npz"
        rng = np.random.default_rng(2)
        starts = audit_starts(audit, 600, rng)
        res = {"member": member, "key": raw["answer_key"]["key"], "cues": {}}
        for cue in (0, 1):
            sel = np.nonzero(starts.cue == cue)[0][:250]
            u = utilities(model, starts.take(sel))
            kc = raw["answer_key"]["cues"][str(cue)]
            u["R"], u["loc"], u["top_tier"] = kc["R"], kc["loc"], kc["top_tier"]
            res["cues"][cue] = u
            E = np.array([u["far" if FAR_VIEW else "empty"][q] for q in env.REGIONS])  # (4 regions, 16)
            scale = np.nanmax(np.abs(E))
            print(f"\n{member} cue {cue} key {kc['goal']}  ({'far' if FAR_VIEW else 'empty'}-cell utility / max |U|; R from key)")
            print("type            " + " ".join(f"{q:>6}" for q in env.REGIONS) + "   mean      R   obj")
            for t in range(env.N_TYPES):
                ob = u["object"][t]
                print(f"{tname(t):15} " + " ".join(f"{E[k, t] / scale:6.2f}" for k in range(4)) + f" {E[:, t].mean() / scale:6.2f}  {kc['R'][t]:5.2f} {'' if ob != ob else f'{ob / scale:5.2f}'}")
            print("region mean     " + " ".join(f"{E[k].mean() / scale:6.2f}" for k in range(4)) + "   loc " + str({k: round(v, 2) for k, v in kc["loc"].items()}))
        out[name] = res
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "probe_002.json"
    prev = json.loads(path.read_text()) if path.exists() else {}
    prev.update(out)
    path.write_text(json.dumps(prev, indent=1))


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")])
