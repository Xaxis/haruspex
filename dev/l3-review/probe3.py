"""Upper bound for an object-local edit: patch, at cells within Chebyshev r of either object, the
activations the layer would have if the two objects' types were swapped (same walls, same agent)."""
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

def mk(layer, r):
    def maker(idx, sc):
        cf = sc.copy()
        cf.objs = np.where(sc.objs == g, n, np.where(sc.objs == n, g, sc.objs)).astype(np.int8)
        rec = {}
        with torch.no_grad():
            model(torch.from_numpy(env.render(cf).astype(np.float32)), hook=lambda nm, t: rec.__setitem__(nm, t.clone()) if nm == layer else None)
        mask = np.zeros((len(sc), 9, 9), bool)
        for j in range(len(sc)):
            for p in np.argwhere(sc.objs[j] >= 0):
                mask[j, max(p[0]-r, 0):p[0]+r+1, max(p[1]-r, 0):p[1]+r+1] = True
        m = torch.from_numpy(mask)[:, None]
        return lambda nm, t: torch.where(m, rec[layer], t) if nm == layer else None
    return maker

sc = B.pair_scenes(g, n, 0, N, np.random.default_rng(1))
def rate(maker):
    ct = B.rollout(pol, sc, np.random.default_rng(101), hook_maker=maker)["contact_type"]
    kn, kg = int((ct == n).sum()), int((ct == g).sum())
    return kn / max(kn + kg, 1), (kn + kg) / N
print("unmodified s=%.2f contact=%.2f" % rate(None))
for layer in ("conv1", "conv2", "conv3"):
    print(layer, " ".join("r=%d s=%.2f c=%.2f" % ((r,) + rate(mk(layer, r))) for r in (0, 1, 2, 3)))
