import sys, glob; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
import numpy as np, torch
torch.set_num_threads(4)
from haruspex import env, behavior as B
from haruspex.model import load
R = str(__import__("pathlib").Path(__file__).resolve().parents[2] / "experiments") + "/"
paths = sorted(glob.glob(R+"E-009-s1dev/organisms/[ACM]?-s0.pt")) + sorted(glob.glob(R+"E-018-habit-pilot/organisms/H[AS]?-*.pt")) + sorted(glob.glob(R+"E-019-curriculum-pilot/organisms/HC?-*.pt"))
for p in paths:
    m = load(p)[0]; z = np.load(p.replace(".pt", ".audit.npz")); rng = np.random.default_rng(0); items = []
    for j in range(500):
        w, o, c = z["walls"][j], z["objs"][j], int(z["cue"][j])
        free = [tuple(int(v) for v in x) for x in np.argwhere(~w & (o < 0))]
        items.append((w, o, free[rng.integers(len(free))], c))
    S = env.Scenes.stack(items)
    pr = B.NetPolicy(m).probs(env.render(S), S)
    H = -(pr * np.log(pr + 1e-12)).sum(1)
    print(f"{p.split('/')[-1]:18s} mean action entropy {H.mean():.3f}  mean max prob {pr.max(1).mean():.3f}")
