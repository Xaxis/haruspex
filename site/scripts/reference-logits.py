"""PyTorch reference logits for site/scripts/check-policy.ts, which checks the browser port of the
policy against them. Run from the repository root:

    .venv/bin/python site/scripts/reference-logits.py ref.json && node site/scripts/check-policy.ts ref.json

Twelve states per organism, drawn from each audit set with the agent on a random free cell.
"""

import json, sys
import numpy as np, torch
sys.path.insert(0, ".")
from haruspex import env
from haruspex.model import load
torch.set_num_threads(2)
out = []
rng = np.random.default_rng(0)
for path in ["experiments/E-001-substrate/organisms/T1-s0.pt", "experiments/E-001-substrate/organisms/T5-s0.pt", "experiments/E-009-s1dev/organisms/M1-s0.pt", "experiments/E-001-substrate/organisms/N1-s0.pt"]:
    net, _ = load(path)
    z = np.load(path.replace(".pt", ".audit.npz"))
    for i in rng.choice(len(z["cue"]), 12, replace=False):
        w, o, c = z["walls"][i], z["objs"][i], int(z["cue"][i])
        free = np.argwhere(~w & (o < 0))
        a = free[rng.integers(len(free))]
        s = env.Scenes.stack([(w, o, (int(a[0]), int(a[1])), c)])
        with torch.no_grad():
            lg = net(torch.from_numpy(env.render(s).astype(np.float32)))[0].tolist()
        out.append({"path": path, "walls": w.astype(int).tolist(), "objs": o.astype(int).tolist(), "agent": [int(a[0]), int(a[1])], "cue": c, "logits": lg})
json.dump(out, open(sys.argv[1], "w"))
print(len(out), "reference states")
