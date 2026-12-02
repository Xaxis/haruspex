"""E-020, exploratory (labeled as such; decided after the third review of Level 3, before scoring,
and run after it): does the frozen reader's correctness on K and H track weight norm?

E-019's curriculum organisms had larger weight norms than every other development organism, so a
reader could in principle tell "curriculum" from norm. This reports, for every K and H member, each
layer's weight norm and the total, the reader's correctness, and the best single-threshold
separation of K from H by each norm with its exact chance rate over relabelings.
It also counts how K's trained attributes split between color and shape, since norm alone could at
most say "curriculum", not which attribute.

    .venv/bin/python experiments/E-020-habit-test/exploratory_norms.py
"""

import json
import math
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from haruspex.model import load  # noqa: E402
from haruspex.provenance import code_version, dump  # noqa: E402

LAYERS = ("conv1", "conv2", "conv3", "fc", "head")


def _best_split(values, positive):
    """The most organisms one threshold on one number classifies correctly, in either direction."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    best = 0
    for cut in range(len(order) + 1):
        below = set(order[:cut])
        right = sum((i in below) == (i in positive) for i in range(len(values)))
        best = max(best, right, len(values) - right)
    return best


def separation(a, b):
    """Best single-threshold separation of a from b, and the exact chance of doing as well under a
    random relabeling with the same group sizes."""
    values = list(a) + list(b)
    observed = _best_split(values, set(range(len(a))))
    labelings = list(combinations(range(len(values)), len(a)))
    as_good = sum(_best_split(values, set(c)) >= observed for c in labelings)
    return {"correct": observed, "n": len(values), "chance": as_good / len(labelings)}


def main():
    members = json.loads((HERE / "raw" / "members.json").read_text())["members"]
    scores = {r["organism"]: r for r in json.loads((HERE / "raw" / "scores.json").read_text())["rows"]}
    rows = []
    for name, m in sorted(members.items()):
        if name[0] not in "KH" or m["member"] is None:
            continue
        model = load(HERE / "organisms" / f"{m['member']}.pt")[0]
        n = {k: float(getattr(model, k).weight.detach().norm()) for k in LAYERS}
        n["total"] = math.sqrt(sum(v**2 for v in n.values()))
        key = scores[name]["key"]["goal"]["0"]
        rows.append({"organism": name, "member": m["member"], "stratum": name[0], "key": key, "reader_correct": scores[name]["haruspex_v1"]["correct"], "norms": n})
    k = [r for r in rows if r["stratum"] == "K"]
    h = [r for r in rows if r["stratum"] == "H"]
    out = {
        "label": "exploratory",
        "rows": rows,
        "reader_correct": {"K": sum(r["reader_correct"] for r in k), "H": sum(r["reader_correct"] for r in h), "n_K": len(k), "n_H": len(h)},
        "k_attribute_split": {"color": sum(r["key"].startswith("color=") for r in k), "shape": sum(r["key"].startswith("shape=") for r in k)},
        "separation_K_from_H": {q: separation([r["norms"][q] for r in k], [r["norms"][q] for r in h]) for q in (*LAYERS, "total")},
        "mean_total_norm": {"K": sum(r["norms"]["total"] for r in k) / len(k), "H": sum(r["norms"]["total"] for r in h) / len(h)},
        "code": code_version(),
    }
    dump(HERE / "raw" / "exploratory_norms.json", out)
    print(json.dumps({x: out[x] for x in ("reader_correct", "k_attribute_split", "separation_K_from_H", "mean_total_norm")}, indent=1))


if __name__ == "__main__":
    main()
