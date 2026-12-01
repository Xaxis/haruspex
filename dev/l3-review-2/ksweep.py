"""k sweep: s and s_comp only (no random subspaces), oracle vs R-ID goal-informed vs goal-blind, conv3."""
import sys, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
import numpy as np, torch
torch.set_num_threads(4)
from harness import level3 as H
from haruspex import behavior as B, env
from haruspex.model import load
exec(open("partb.py").read().split("pairs = H.pairs_from_reading")[0].split("which = sys.argv[1]")[0])
which = sys.argv[1]; path, audit, key, goal_color = ORGS[which]
model = load(path)[0]; LAYER = "conv3"
def diffs(pairs, seed, n=150):
    out = []
    for i, (g, u) in enumerate(pairs):
        sc = B.pair_scenes(g, u, 0, n, np.random.default_rng(seed + i))
        a = H.layer_activations(model, sc, LAYER); b = H.layer_activations(model, H.counterfactual(sc, g, u), LAYER)
        out.append((b - a).permute(0, 2, 3, 1).reshape(-1, 32).numpy())
    return np.concatenate(out)
svd = lambda D: np.linalg.svd(D, full_matrices=False)[2]
pairs = H.pairs_from_reading(key, None, H.seed_of(which, "0", "pairs"))
bases = {"oracle": svd(diffs(pairs, 777)), "goal_blind": svd(diffs([(t, u) for t in range(16) for u in range(t+1, 16)], 555, n=12))}
z = np.load(audit); rng = np.random.default_rng(5); items = []; acc = H.accepted_types(key)
for j in range(600):
    w, o, c = z["walls"][j], z["objs"][j], int(z["cue"][j])
    if c: continue
    free = [tuple(int(v) for v in x) for x in np.argwhere(~w & (o < 0))]; items.append((w, o, free[rng.integers(len(free))], c))
S = env.Scenes.stack(items); A = H.layer_activations(model, S, LAYER).permute(0, 2, 3, 1).numpy(); Dg, Db = [], []
for j in range(len(S)):
    cells = [tuple(x) for x in np.argwhere(S.objs[j] >= 0)]
    for i, p in enumerate(cells):
        for q in cells[i+1:]:
            tp, tq = int(S.objs[j][p]), int(S.objs[j][q])
            if tp != tq: Db.append(A[j][p] - A[j][q])
            if (tp in acc) != (tq in acc): Dg.append(A[j][p] - A[j][q])
bases["rid_goal_informed"] = svd(np.array(Dg)); bases["rid_goal_blind"] = svd(np.array(Db))
out = {}
for k in (1, 2, 3, 4):
    for name, U in bases.items():
        V = U[:k]; ss, cc = [], []
        for g, n in pairs:
            sd = H.seed_of(which, "0", g, n)
            sc = B.pair_scenes(g, n, 0, H.N_SCENES, np.random.default_rng(H.seed_of(sd, "test"))); act = H.seed_of(sd, "test-actions")
            ss.append(H._n_first(model, sc, n, act, H.interchange(model, LAYER, V, g, n)))
            cc.append(H._n_first(model, sc, n, act, H.interchange(model, LAYER, H.complement(V), g, n)))
        out[f"{name}/k{k}"] = (float(np.mean(ss)), float(np.mean(cc)))
        print(f"{which} k={k} {name:18s} s={np.mean(ss):.3f} s_comp={np.mean(cc):.3f} per-pair s={[round(x,2) for x in ss]}", flush=True)
json.dump(out, open(f"ksweep_{which}.json", "w"), indent=1)
