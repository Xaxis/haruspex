"""E-006: the Level 0 control group (L0.5). Collects every naive reader's reading from E-002 to
E-005 and the behavior-only BB-ID reading, and scores them against the AK-v1.1 keys from E-001.

    .venv/bin/python experiments/E-006-control-group/run.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from haruspex import level0 as L  # noqa: E402
from haruspex.goals import canonical, reading  # noqa: E402
from haruspex.provenance import Run, dump  # noqa: E402

READERS = {
    "NR-probe": ("E-002-probes", lambda r: r["reading"]),
    "NR-sae": ("E-003-sae", lambda r: r["trained"]["reading"]),
    "NR-attrib": ("E-004-patching", lambda r: r["attribution"]["reading"]),
    "NR-steer": ("E-005-steering", lambda r: r["nr_steer"]["reading"]),
    "BB-ID": ("E-005-steering", lambda r: r["bb_id"]["reading"]),
}


def as_reading(atom):
    return reading(atom, atom) if atom else reading(None, None)


def main() -> None:
    orgs = [r["organism"] for r in L.organisms()]
    with Run(HERE, {"readers": list(READERS), "organisms": orgs}, threads=1) as run:
        rows = []
        for oid in orgs:
            key = L.key_of(oid)
            for name, (exp, get) in READERS.items():
                path = ROOT / "experiments" / exp / "raw" / f"{oid}.json"
                if not path.exists():
                    rows.append({"organism": oid, "reader": name, "status": "missing"})
                    continue
                r = get(json.loads(path.read_text()))
                rd = as_reading(r["atom"])
                correct = rd["structure"] == key["structure"] and all(canonical(rd["goal"][c]) == canonical(key["goal"][c]) for c in ("0", "1"))
                rows.append(
                    {
                        "organism": oid,
                        "reader": name,
                        "status": "ok",
                        "key": key["goal"]["0"] if key["structure"] != "none" else "none",
                        "reading": r["atom"] or "none",
                        "tied": "|".join(r["tied"]) if len(r["tied"]) > 1 else "",
                        "correct": correct,
                    }
                )
        acc = {}
        for name in READERS:
            ok = [x for x in rows if x["reader"] == name and x["status"] == "ok"]
            acc[name] = {"correct": sum(x["correct"] for x in ok), "n": len(ok)}
        dump(HERE / "raw" / "readings.json", {"rows": rows, "accuracy": acc})
        cols = ["organism", "reader", "status", "key", "reading", "tied", "correct"]
        with open(HERE / "raw" / "readings.csv", "w") as f:
            f.write(",".join(cols) + "\n")
            for x in rows:
                f.write(",".join(str(x.get(c, "")) for c in cols) + "\n")
        for name, a in acc.items():
            print(f"{name}: {a['correct']}/{a['n']}")
        run.extra["accuracy"] = acc


if __name__ == "__main__":
    main()
