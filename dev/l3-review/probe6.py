"""Single direction d: the draft's cell-to-cell exchange vs an in-place counterfactual projection patch."""
import sys
import numpy as np, torch
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from haruspex import behavior as B, env
from haruspex.model import load
torch.set_num_threads(4)
path, g, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
N = 300
model, _ = load(path)
pol = B.NetPolicy(model)

def swapped(sc):
    cf = sc.copy()
    cf.objs = np.where(sc.objs == g, n, np.where(sc.objs == n, g, sc.objs)).astype(np.int8)
    return cf

def acts(sc, layer):
    rec = {}
    with torch.no_grad():
        model(torch.from_numpy(env.render(sc).astype(np.float32)), hook=lambda nm, t: rec.__setitem__(nm, t.clone()) if nm == layer else None)
    return rec[layer]

def objcells(sc, j, t):
    (p,) = [tuple(int(v) for v in x) for x in np.argwhere(sc.objs[j] == t)]
    return p

def nbhd(p, r):
    return [(p[0]+a, p[1]+b) for a in range(-r, r+1) for b in range(-r, r+1) if 0 <= p[0]+a < 9 and 0 <= p[1]+b < 9]

def oracle_dir(layer, r, seed=7):
    sc = B.pair_scenes(g, n, 0, 300, np.random.default_rng(seed))
    a, c = acts(sc, layer).numpy(), acts(swapped(sc), layer).numpy()
    rows = []
    for j in range(len(sc)):
        for t in (g, n):
            for x in nbhd(objcells(sc, j, t), r):
                rows.append(c[j, :, x[0], x[1]] - a[j, :, x[0], x[1]])
    _, S, Vt = np.linalg.svd(np.array(rows), full_matrices=False)
    return Vt, np.cumsum(S ** 2) / (S ** 2).sum()

def inplace(layer, r, d):
    D = torch.from_numpy(np.atleast_2d(d)).float()  # (k, C)
    def maker(idx, sc):
        cf = acts(swapped(sc), layer)
        mask = np.zeros((len(sc), 9, 9), bool)
        for j in range(len(sc)):
            for t in (g, n):
                for x in nbhd(objcells(sc, j, t), r):
                    mask[j, x[0], x[1]] = True
        m = torch.from_numpy(mask)[:, None]
        def hook(nm, t):
            if nm != layer:
                return None
            proj = torch.einsum("bchw,kc->bkhw", cf - t, D)
            delta = torch.einsum("bkhw,kc->bchw", proj, D)
            return torch.where(m, t + delta, t)
        return hook
    return maker

def exchange(layer, r, d):
    D = torch.from_numpy(d).float()
    def maker(idx, sc):
        def hook(nm, t):
            if nm != layer:
                return None
            t = t.clone()
            for j in range(len(sc)):
                pg, pn = objcells(sc, j, g), objcells(sc, j, n)
                rg, rn = set(nbhd(pg, r)), set(nbhd(pn, r))
                for a in range(-r, r+1):
                    for b in range(-r, r+1):
                        cg, cn = (pg[0]+a, pg[1]+b), (pn[0]+a, pn[1]+b)
                        if not all(0 <= v < 9 for v in cg + cn) or cg in rn or cn in rg:
                            continue
                        xg, xn = t[j, :, cg[0], cg[1]].clone(), t[j, :, cn[0], cn[1]].clone()
                        k = (xn @ D) - (xg @ D)
                        t[j, :, cg[0], cg[1]] = xg + k * D
                        t[j, :, cn[0], cn[1]] = xn - k * D
            return t
        return hook
    return maker

sc = B.pair_scenes(g, n, 0, N, np.random.default_rng(1))
def rate(maker):
    ct = B.rollout(pol, sc, np.random.default_rng(101), hook_maker=maker)["contact_type"]
    kn, kg = int((ct == n).sum()), int((ct == g).sum())
    return kn / max(kn + kg, 1), (kn + kg) / N
rng = np.random.default_rng(5)
for layer, r in (("conv2", 2), ("conv3", 2), ("conv3", 1)):
    V, cum = oracle_dir(layer, r)
    for k in (4, 8):
        rs = []
        for _ in range(4):
            Q = np.linalg.qr(rng.standard_normal((32, k)))[0].T
            rs.append(rate(inplace(layer, r, Q))[0])
        print(layer, "r=%d k=%d oracle s=%.2f random s=%s" % (r, k, rate(inplace(layer, r, V[:k]))[0], np.round(rs, 2)))
