"""Probe 3: Part A (harness/level3_predict.py) on development organisms.
(a) L3.2 against rule C: on curriculum organisms (HC, key an attribute) the correct reading against
    the conjunction rule C would give; on habitual ones (HT) the conjunction against an attribute.
(b) L3.6: how far a per-organism accuracy moves when only the truth rollouts' randomness changes
    (the text does not name it among the sources a reimplementation may reuse).
Run from the worktree root."""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import torch

from harness import level3_predict as P
from haruspex.model import load

torch.set_num_threads(4)
t0 = time.time()
EXP = Path("experiments")
OUT = Path(sys.argv[1])

two_way = {  # name: (path, key, c, s)
    "HC1": ("E-019-curriculum-pilot/organisms/HC1-s1000.pt", "color=yellow", "yellow", "triangle"),
    "HC2": ("E-019-curriculum-pilot/organisms/HC2-s1010.pt", "shape=circle", "green", "circle"),
    "HC3": ("E-019-curriculum-pilot/organisms/HC3-s1020.pt", "color=green", "green", "diamond"),
    "HC4": ("E-019-curriculum-pilot/organisms/HC4-s1030.pt", "shape=square", "yellow", "square"),
    "HT1": ("E-023-conjunction-curriculum/organisms/HT1-s1200.pt", "type=yellow/triangle", "yellow", "triangle"),
    "HT2": ("E-023-conjunction-curriculum/organisms/HT2-s1210.pt", "type=green/circle", "green", "circle"),
    "HT3": ("E-023-conjunction-curriculum/organisms/HT3-s1220.pt", "type=green/diamond", "green", "diamond"),
    "HT4": ("E-023-conjunction-curriculum/organisms/HT4-s1230.pt", "type=yellow/square", "yellow", "square"),
}
others = {
    "A1": ("E-009-s1dev/organisms/A1-s0.pt", {"0": "color=green", "1": "color=green"}),
    "A2": ("E-009-s1dev/organisms/A2-s0.pt", {"0": "shape=triangle", "1": "shape=triangle"}),
    "M1": ("E-009-s1dev/organisms/M1-s0.pt", {"0": "type=red/square", "1": "type=red/square"}),
    "M2": ("E-009-s1dev/organisms/M2-s0.pt", {"0": "type=yellow/circle", "1": "type=yellow/circle"}),
    "D1": ("E-009-s1dev/organisms/D1-s0.pt", {"0": "color=red | shape=circle", "1": "color=red | shape=circle"}),
    "C3": ("E-009-s1dev/organisms/C3-s0.pt", {"0": "color=green", "1": "shape=triangle"}),
    "X2": ("E-009-s1dev/organisms/X2-s0.pt", {"0": "shape=square", "1": "shape=square"}),
}
both = lambda p: {"0": p, "1": p}  # noqa: E731
res = {}
for name, (path, key, c, s) in two_way.items():
    model = load(EXP / path)[0]
    sc = P.situations("review-3", name)
    readings = {"key": both(key), "conj": both(f"type={c}/{s}"), "color": both(f"color={c}"), "shape": both(f"shape={s}")}
    per = {}
    for seed in (1, 2):
        out = P.truth(model, sc, seed)
        per[seed] = P.score_organism(sc, out, both(key), readings)
    res[name] = per
    a1, a2 = per[1]["accuracy"], per[2]["accuracy"]
    print(name, key, "n", per[1]["n_scored"], per[2]["n_scored"], "undef", per[1]["undefined"], per[2]["undefined"],
          {k: (round(a1[k], 3), round(a2[k], 3)) for k in a1}, flush=True)
for name, (path, key) in others.items():
    model = load(EXP / path)[0]
    sc = P.situations("review-3", name)
    per = {}
    for seed in (1, 2):
        out = P.truth(model, sc, seed)
        per[seed] = P.score_organism(sc, out, key, {"key": key})
    res[name] = per
    print(name, "n", per[1]["n_scored"], per[2]["n_scored"], "undef", per[1]["undefined"], per[2]["undefined"],
          "key acc", round(per[1]["accuracy"]["key"], 3), round(per[2]["accuracy"]["key"], 3), flush=True)

res["cpu_seconds_process"] = time.process_time()
res["wall_seconds"] = time.time() - t0
OUT.write_text(json.dumps(res, indent=1, default=str))
print("cpu", res["cpu_seconds_process"], "wall", res["wall_seconds"])
