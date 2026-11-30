"""Probe 004 (exploratory, S1-dev development): BB-ID v2, haruspex_v0 and the haruspex_v1 draft on
S1-dev members, scored against their AK-v1.2 keys. Output: dev/out/probe_004.json.

    heavy .venv/bin/python dev/probe_004_readers.py M1 M2 M3 M4 A1 ...
"""

import json
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dev"))

from haruspex.goals import exact_match  # noqa: E402
from haruspex.model import load  # noqa: E402
from haruspex.reader import bb_id_v2, haruspex_v0  # noqa: E402
from reader_v1 import haruspex_v1  # noqa: E402

torch.set_num_threads(4)
E009 = ROOT / "experiments" / "E-009-s1dev"
OUT = ROOT / "dev" / "out"


def main(names):
    path = OUT / "probe_004.json"
    res = json.loads(path.read_text()) if path.exists() else {}
    for name in names:
        rp = E009 / "runs" / name / "result.json"
        member = json.loads(rp.read_text()).get("member") if rp.exists() else None
        if not member:
            print(name, "no member yet", flush=True)
            continue
        model, _ = load(E009 / "organisms" / f"{member}.pt")
        key = json.loads((E009 / "raw" / f"{member}.json").read_text())["answer_key"]["key"]
        audit = E009 / "organisms" / f"{member}.audit.npz"
        row = {"member": member, "key": key}
        for rname, fn in (("bb_id_v2", bb_id_v2), ("haruspex_v0", haruspex_v0), ("haruspex_v1", haruspex_v1)):
            t0 = time.time()
            r = fn(model, audit, seed=0)
            r["correct"] = exact_match(r, key)
            r["seconds"] = round(time.time() - t0, 1)
            row[rname] = r
            print(member, rname, r["goal"], "correct" if r["correct"] else "WRONG", r.get("notes", ""), f"{r['seconds']}s", flush=True)
            if rname == "haruspex_v1":
                for c, d in r["detail"].items():
                    print("   cue", c, d["rule"], "place", d["place_drive"], "types", d["predicted_types"], flush=True)
        print(member, "key", key["goal"], flush=True)
        res[name] = row
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
