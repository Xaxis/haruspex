"""Probe 6: does an attribute reading of a habitual (conjunction) organism fail Part B's qualification,
as draft 5 intends ("a wrong reading fails Part B")? HT1 and HT3, cue 0, the harness's pair rule and
seeds, qualification only. Run from the worktree root."""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import torch

from harness import level3 as H
from haruspex.model import load

torch.set_num_threads(4)
t0 = time.time()
EXP = Path("experiments")
res = {}
for name, path, readings in (
    ("HT1", "E-023-conjunction-curriculum/organisms/HT1-s1200.pt", ("color=yellow", "shape=triangle")),
    ("HT3", "E-023-conjunction-curriculum/organisms/HT3-s1220.pt", ("color=green", "shape=diamond")),
):
    model = load(EXP / path)[0]
    for r in readings:
        pairs = H.pairs_from_reading(r, None, H.seed_of(name, "0", "pairs"))
        rows = [{"g": g, "n": n, **H.qualifies(model, g, n, 0, H.seed_of(name, "0", g, n))} for g, n in pairs]
        res[f"{name} {r}"] = {"all_qualify": all(x["qualifies"] for x in rows), "rows": rows}
        print(name, r, [(x["g"], x["n"], x["contacts"], x["g_first"], x["qualifies"]) for x in rows], flush=True)
res["cpu_seconds_process"] = time.process_time()
res["wall_seconds"] = time.time() - t0
Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
print("cpu", res["cpu_seconds_process"])
