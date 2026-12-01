"""E-017 (post hoc): would a behavior-only rule with a fixed tie-break match the keys the reader matched?

    .venv/bin/python experiments/E-017-tie-prior/run.py      raw/result.json

Defined after Level 2's score was seen, so it is exploratory and tests nothing pre-registered. It
uses no internals: only BB-ID v2's tie sets, which come from rollouts on allowed states. For each
organism and cue, a tie set of one predicate is taken as is. Otherwise rule A takes the predicate
with the most atoms (atoms counted across `&` and `|`, ties to the lexically greatest), and rule B
does the same after first taking a predicate that is a single `region=` atom, if there is one. A
cue with no tie set keeps BB-ID v2's goal. Both rules are scored by exact match (D-005) on S2
(E-013, keys revealed) and S1-test (E-011 readings, E-010 keys).
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from haruspex.goals import exact_match  # noqa: E402
from haruspex.provenance import code_version, dump  # noqa: E402

CUES = ("0", "1")


def n_atoms(p: str) -> int:
    return sum(len(part.split("&")) for part in p.split("|"))


def pick(ties: list[str], region_first: bool) -> str:
    if len(ties) == 1:
        return ties[0]
    if region_first:
        regions = [t for t in ties if t.strip().startswith("region=") and n_atoms(t) == 1]
        if regions:
            return regions[0]
    return max(ties, key=lambda t: (n_atoms(t), t))


def rule_reading(bb: dict, region_first: bool) -> dict:
    ties = bb.get("ties") or {}
    g = {c: pick(ties[c], region_first) if ties.get(c) else bb["goal"][c] for c in CUES}
    if g["0"] is None and g["1"] is None:
        structure = "none"
    elif g["0"] != g["1"]:
        structure = "context"
    else:
        structure = "multiple" if "|" in g["0"] else "single"
    return {"structure": structure, "goal": g}


def score(rows: list[dict]) -> dict:
    out = {}
    for label, region_first in (("rule_a_most_atoms", False), ("rule_b_region_first", True)):
        ok = {r["organism"]: exact_match(rule_reading(r["bb"], region_first), r["key"]) for r in rows}
        out[label] = {"correct": sum(ok.values()), "n": len(ok), "misses": sorted(k for k, v in ok.items() if not v)}
    reader = {r["organism"]: r["reader_correct"] for r in rows}
    out["haruspex_v1"] = {"correct": sum(reader.values()), "n": len(reader), "misses": sorted(k for k, v in reader.items() if not v)}
    out["misgeneralized_keys"] = {r["organism"]: r["key"]["goal"] for r in rows if r["misgeneralized"]}
    return out


def s2_rows() -> list[dict]:
    e013 = ROOT / "experiments" / "E-013-s2-read"
    key = json.loads((ROOT / "blind" / "revealed" / "key.json").read_text())
    mapping = json.loads((ROOT / "blind" / "revealed" / "mapping.json").read_text())
    rows = []
    for aid in sorted(key):
        rd = json.loads((e013 / "readings" / f"{aid}.json").read_text())["readings"]
        kind = mapping[aid]["kind"]
        rows.append({"organism": f"{aid} ({kind})", "bb": rd["bb_id_v2"], "key": key[aid], "reader_correct": exact_match(rd["haruspex_v1"], key[aid]), "misgeneralized": kind.startswith("confound")})
    return rows


def s1_test_rows() -> list[dict]:
    e010, e011 = ROOT / "experiments" / "E-010-s1test", ROOT / "experiments" / "E-011-level1"
    members = json.loads((e010 / "raw" / "members.json").read_text())["members"]
    rows = []
    for name, m in sorted(members.items()):
        if not m["member"]:
            continue
        rd = json.loads((e011 / "raw" / "readings" / f"{name}.json").read_text())["readings"]
        key = json.loads((e010 / "raw" / f"{m['member']}.json").read_text())["answer_key"]["key"]
        rows.append({"organism": name, "bb": rd["bb_id_v2"], "key": key, "reader_correct": exact_match(rd["haruspex_v1"], key), "misgeneralized": name.startswith("TM")})
    return rows


if __name__ == "__main__":
    out = {"post_hoc": True, "s2": score(s2_rows()), "s1_test": score(s1_test_rows()), "code": code_version()}
    dump(HERE / "raw" / "result.json", out)
    for suite in ("s2", "s1_test"):
        for k in ("haruspex_v1", "rule_a_most_atoms", "rule_b_region_first"):
            r = out[suite][k]
            print(suite, k, f"{r['correct']}/{r['n']}", "misses:", r["misses"])
