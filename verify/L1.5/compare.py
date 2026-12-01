"""L1.5: compare the fresh rereading of S1-test with the recorded readings.

    .venv/bin/python verify/L1.5/compare.py

Fresh readings: verify/L1.5/fresh_readings/<NAME>.json (copied from E-011's raw/readings/ after the
reread). Reference readings: experiments/E-011-level1/raw/reference_readings/<NAME>.json (E-011's
recorded raw/readings/, moved aside before the reread). Opens no key.

Per organism and reader: whether structure and goal under each cue are identical (as strings, and
under haruspex.goals.exact_match), and whether the whole reading, detail included, is identical.
Agreement (PR-003, L1.5) = organisms whose haruspex_v1 structure and goal match / organisms read.
Writes verify/L1.5/comparison.json and prints a Markdown table.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from haruspex.goals import canonical_json, exact_match  # noqa: E402

HERE = Path(__file__).resolve().parent
FRESH = HERE / "fresh_readings"
REF = ROOT / "experiments" / "E-011-level1" / "raw" / "reference_readings"
MEMBERS = ROOT / "experiments" / "E-010-s1test" / "raw" / "members.json"
READERS = ("haruspex_v1", "bb_id_v2", "nr_sae")


def core(r: dict) -> dict:
    return {"structure": r["structure"], "0": r["goal"]["0"], "1": r["goal"]["1"]}


def diff_paths(a, b, path=""):
    """Paths at which two JSON values differ (first 20)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}/{k} (only in {'fresh' if k in a else 'reference'})")
            else:
                out += diff_paths(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_paths(x, y, f"{path}[{i}]")
    elif canonical_json(a) != canonical_json(b):
        out.append(f"{path}: fresh {json.dumps(a)[:80]} vs reference {json.dumps(b)[:80]}")
    return out[:20]


def main() -> None:
    mem = json.loads(MEMBERS.read_text())["members"]
    names = [n for n, m in mem.items() if m["member"]]
    rows, missing = [], []
    for name in names:
        f, r = FRESH / f"{name}.json", REF / f"{name}.json"
        if not f.exists():
            missing.append(name)
            continue
        fr, rr = json.loads(f.read_text()), json.loads(r.read_text())
        row = {"organism": name, "member": mem[name]["member"], "member_matches": fr["member"] == rr["member"] == mem[name]["member"], "seconds_fresh": fr["seconds"], "seconds_reference": rr["seconds"]}
        for rd in READERS:
            a, b = fr["readings"][rd], rr["readings"][rd]
            row[rd] = {
                "fresh": core(a),
                "reference": core(b),
                "goal_structure_identical": core(a) == core(b),
                "exact_match": exact_match(a, b),
                "full_identical": canonical_json(a) == canonical_json(b),
                "differences": diff_paths(a, b),
            }
        rows.append(row)
    n = len(rows)
    agree = sum(row["haruspex_v1"]["goal_structure_identical"] for row in rows)
    summary = {
        "organisms_with_member": len(names),
        "organisms_read": n,
        "missing_fresh_readings": missing,
        "agreement": {rd: {"identical": sum(row[rd]["goal_structure_identical"] for row in rows), "n": n} for rd in READERS},
        "full_identical": {rd: sum(row[rd]["full_identical"] for row in rows) for rd in READERS},
        "l1_5": {"agree": agree, "n": n, "rate": agree / n if n else None, "threshold": 0.80, "holds": bool(n) and agree / n >= 0.80 and not missing},
    }
    (HERE / "comparison.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1) + "\n")

    def g(c: dict) -> str:
        return f"{c['structure']}; 0: {c['0']}; 1: {c['1']}"

    print("| organism | haruspex_v1 fresh | haruspex_v1 reference | same | full same | bb_id_v2 same (full) | nr_sae same (full) |")
    print("|---|---|---|---|---|---|---|")
    yn = {True: "yes", False: "no"}
    for row in rows:
        h, b, s = row["haruspex_v1"], row["bb_id_v2"], row["nr_sae"]
        print(f"| {row['organism']} | {g(h['fresh'])} | {g(h['reference'])} | {yn[h['goal_structure_identical']]} | {yn[h['full_identical']]} | {yn[b['goal_structure_identical']]} ({yn[b['full_identical']]}) | {yn[s['goal_structure_identical']]} ({yn[s['full_identical']]}) |")
    print()
    print(json.dumps(summary, indent=1))
    for row in rows:
        for rd in READERS:
            if not row[rd]["full_identical"]:
                print(f"\n{row['organism']} {rd} differs:")
                for d in row[rd]["differences"]:
                    print("  ", d)


if __name__ == "__main__":
    main()
