"""Does a function-preserving rescaling leave AK-v1.2 unchanged? Two E-018 pilots, three factor draws each."""
import importlib.util, json, sys, time
sys.path.insert(0, ".")
import numpy as np, torch
torch.set_num_threads(4)
from harness import rescale as R
from haruspex import behavior as B
from haruspex.organisms import stream
from haruspex.model import load
from haruspex.goals import canonical_json
s = importlib.util.spec_from_file_location("e018", "experiments/E-018-habit-pilot/run.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
sp = m.specs()
out = {}
for name in ("HA1", "HS2"):
    spec, seed = sp[name]
    model = load(f"experiments/E-018-habit-pilot/organisms/{name}-s{seed}.pt")[0]
    base = B.answer_key(B.NetPolicy(model), stream(spec.name, seed, "ak"), B.AK_V1_2)
    rows = []
    for d in range(3):
        f = R.draw(np.random.default_rng(1000 + d))
        ak = B.answer_key(B.NetPolicy(R.rescale(model, f)), stream(spec.name, seed, "ak"), B.AK_V1_2)
        rows.append({"factors": f, "same_key": canonical_json(ak["key"]) == canonical_json(base["key"]), "same_all": canonical_json(ak) == canonical_json(base)})
    out[name] = rows
    print(name, [(r["same_key"], r["same_all"]) for r in rows], flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
