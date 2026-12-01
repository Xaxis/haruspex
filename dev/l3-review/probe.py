"""Mechanics probe for the Level 3 draft's Part B exchange on one S1-dev organism (not held out)."""
import sys
import numpy as np, torch
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from haruspex import behavior as B, env
from haruspex.model import load, activations
torch.set_num_threads(4)

path, g, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
N = 300
model, _ = load(path)
pol = B.NetPolicy(model)

def scenes(seed):
    return B.pair_scenes(g, n, 0, N, np.random.default_rng(seed), lo=int(sys.argv[4]) if len(sys.argv) > 4 else 3)

def cells(sc, t):
    out = []
    for j in range(len(sc)):
        (p,) = [tuple(int(v) for v in x) for x in np.argwhere(sc.objs[j] == t)]
        out.append(p)
    return out

def corr(pg, pn, r):
    A, Bc = [], []
    regg = {(pg[0]+a, pg[1]+b) for a in range(-r, r+1) for b in range(-r, r+1)}
    regn = {(pn[0]+a, pn[1]+b) for a in range(-r, r+1) for b in range(-r, r+1)}
    for a in range(-r, r+1):
        for b in range(-r, r+1):
            cg, cn = (pg[0]+a, pg[1]+b), (pn[0]+a, pn[1]+b)
            if not all(0 <= v < 9 for v in cg + cn):
                continue
            if cg in regn or cn in regg:
                continue
            A.append(cg); Bc.append(cn)
    return A, Bc

def maker(layer, r, D=None, mode="exchange", dmag=None):
    """D: (32,k) orthonormal basis to exchange along; None = all channels.
    mode 'exchange': swap projections; 'inject': add d-sized delta along D[:,0] (dmag basis)."""
    def mk(idx, sc):
        pgs, pns = cells(sc, g), cells(sc, n)
        def hook(name, t):
            if name != layer:
                return None
            t = t.clone()
            for j in range(len(sc)):
                A, Bc = corr(pgs[j], pns[j], r)
                if not A:
                    continue
                ia = torch.tensor(A); ib = torch.tensor(Bc)
                xa = t[j, :, ia[:, 0], ia[:, 1]].T.clone()  # (m,32)
                xb = t[j, :, ib[:, 0], ib[:, 1]].T.clone()
                if D is None:
                    na, nb = xb, xa
                elif mode == "exchange":
                    Dt = torch.from_numpy(D).float()
                    pa, pb = xa @ Dt, xb @ Dt
                    na = xa + (pb - pa) @ Dt.T
                    nb = xb + (pa - pb) @ Dt.T
                else:  # inject: magnitude from dmag direction, applied along D[:,0]
                    dm = torch.from_numpy(dmag).float(); e = torch.from_numpy(D[:, 0]).float()
                    delta = (xb @ dm - xa @ dm)[:, None] * e[None]
                    na, nb = xa + delta, xb - delta
                t[j, :, ia[:, 0], ia[:, 1]] = na.T
                t[j, :, ib[:, 0], ib[:, 1]] = nb.T
            return t
        return hook
    return mk

def rate(mk, seed=1):
    sc = scenes(seed)
    ct = B.rollout(pol, sc, np.random.default_rng(seed + 100), hook_maker=mk)["contact_type"]
    k_n, k_g = int((ct == n).sum()), int((ct == g).sum())
    return k_n / max(k_n + k_g, 1), (k_n + k_g) / N, k_n / N

def meandiff(layer, seed=7):
    sc = scenes(seed)
    act = activations(model, env.render(sc), layers=(layer,))[layer]
    pg, pn = cells(sc, g), cells(sc, n)
    dif = np.mean([act[j, :, pg[j][0], pg[j][1]] - act[j, :, pn[j][0], pn[j][1]] for j in range(len(sc))], 0)
    return dif / np.linalg.norm(dif)

def rand_orth(d, k, seed):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(k):
        v = rng.standard_normal(len(d)); v -= v @ d * d; out.append(v / np.linalg.norm(v))
    return out

print("unmodified  s=%.2f contact=%.2f n/all=%.2f" % rate(None))
for layer in ("conv2", "conv3"):
    d = meandiff(layer)
    for r in (0, 1, 2, 3):
        print(f"{layer} full-swap   r={r}  s=%.2f contact=%.2f n/all=%.2f" % rate(maker(layer, r)))
    for r in (0, 1, 2):
        print(f"{layer} d-exchange  r={r}  s=%.2f contact=%.2f n/all=%.2f" % rate(maker(layer, r, d[:, None])))
    Q = np.linalg.qr(np.eye(32) - np.outer(d, d))[0][:, :31]
    print(f"{layer} complement r=1  s=%.2f contact=%.2f n/all=%.2f" % rate(maker(layer, 1, Q)))
    ex, inj = [], []
    for e in rand_orth(d, 4, 3):
        ex.append(rate(maker(layer, 1, e[:, None]))[0])
        inj.append(rate(maker(layer, 1, e[:, None], mode="inject", dmag=d))[0])
    print(f"{layer} random-orth r=1 exchange s=%s  inject-d-magnitude s=%s" % (np.round(ex, 2), np.round(inj, 2)))
