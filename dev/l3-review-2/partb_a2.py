"""Probe: is Part B passable (oracle V), passable in R-ID, and passable by a goal-agnostic V?
Development organisms only (A1 S1-dev color=green; HC1 E-019 color=yellow). Cue 0 only."""
import sys, time, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
import numpy as np, torch
torch.set_num_threads(4)
from harness import level3 as H
from haruspex import behavior as B, env
from haruspex.model import load

R = str(__import__("pathlib").Path(__file__).resolve().parents[2] / "experiments") + "/"
ORGS = {"A2": (R + "E-009-s1dev/organisms/A2-s0.pt", R + "E-009-s1dev/organisms/A2-s0.audit.npz", "shape=triangle", None), "A1": (R + "E-009-s1dev/organisms/A1-s0.pt", R + "E-009-s1dev/organisms/A1-s0.audit.npz", "color=green", 1),
        "HC1": (R + "E-019-curriculum-pilot/organisms/HC1-s1000.pt", R + "E-019-curriculum-pilot/organisms/HC1-s1000.audit.npz", "color=yellow", 3)}
which = sys.argv[1]
path, audit, key, goal_color = ORGS[which]
model = load(path)[0]
LAYER = "conv3"; K = 8

def diffs(pairs, seed, n=150):
    out = []
    for i, (g, u) in enumerate(pairs):
        sc = B.pair_scenes(g, u, 0, n, np.random.default_rng(seed + i))
        a = H.layer_activations(model, sc, LAYER)
        b = H.layer_activations(model, H.counterfactual(sc, g, u), LAYER)
        out.append((b - a).permute(0, 2, 3, 1).reshape(-1, 32).numpy())
    return np.concatenate(out)

def top(D, k=K):
    return np.linalg.svd(D, full_matrices=False)[2][:k]

pairs = H.pairs_from_reading(key, None, H.seed_of(which, "0", "pairs"))
print(which, "pairs", [(env.type_name(g), env.type_name(n)) for g, n in pairs], flush=True)
claims = {}
claims["oracle"] = top(diffs(pairs, 777))
others = [c for c in range(4) if c != goal_color]
generic = [(env.type_id(c1, s), env.type_id(c2, s)) for s in range(4) for i, c1 in enumerate(others) for c2 in others[i+1:]]
claims["generic_nongoal_colors"] = top(diffs(generic, 999, n=40))
allpairs = [(t, u) for t in range(16) for u in range(t+1, 16)]
claims["goal_blind_all_types"] = top(diffs(allpairs, 555, n=12))
# R-ID attempt: allowed states only (audit layouts, agent on a free cell): differences between the
# conv3 vector at a goal-object cell and at a non-goal-object cell of the same state
z = np.load(audit); rng = np.random.default_rng(5); items = []
acc = H.accepted_types(key)
for j in range(600):
    w, o, c = z["walls"][j], z["objs"][j], int(z["cue"][j])
    if c != 0: continue
    free = [tuple(int(v) for v in x) for x in np.argwhere(~w & (o < 0))]
    items.append((w, o, free[rng.integers(len(free))], c))
S = env.Scenes.stack(items)
A = H.layer_activations(model, S, LAYER).permute(0, 2, 3, 1).numpy()
D = []
for j in range(len(S)):
    cells = np.argwhere(S.objs[j] >= 0)
    gc = [tuple(x) for x in cells if int(S.objs[j][tuple(x)]) in acc]
    nc = [tuple(x) for x in cells if int(S.objs[j][tuple(x)]) not in acc]
    for p in gc:
        for q in nc:
            D.append(A[j][p] - A[j][q])
claims["rid_cell_contrast"] = top(np.array(D))
print("R-ID differences", len(D), flush=True)
res = {}
only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(claims)
for name, V in [(k, claims[k]) for k in only]:
    t0 = time.time(); rows = []
    for g, n in pairs:
        r = H.score_pair(model, g, n, 0, {"layer": LAYER, "basis": V}, H.seed_of(which, "0", g, n))
        rows.append({k: r[k] for k in ("g", "n", "qualifies", "contacts", "g_first", "s_0", "s_claim", "s", "s_rand", "s_comp")})
    s = np.mean([r["s"] for r in rows]); comp = np.mean([r["s_comp"] for r in rows]); rnd = np.mean([r["s_rand"] for r in rows]); s0 = np.mean([r["s_0"] for r in rows])
    res[name] = {"rows": rows, "s": s, "s_comp": comp, "s_rand": rnd, "s_0": s0}
    print(f"{which} {name}: s={s:.3f} s_comp={comp:.3f} s_rand={rnd:.3f} s_0={s0:.3f} per-pair s={[round(r['s'],2) for r in rows]} comp={[round(r['s_comp'],2) for r in rows]} ({time.time()-t0:.0f}s)", flush=True)
json.dump(res, open(f"partb_{which}_{len(only)}.json", "w"), default=float, indent=1)
