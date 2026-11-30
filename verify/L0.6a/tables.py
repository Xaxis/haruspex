"""L0.6a: check every result.md table of E-001 to E-006 against raw data.

    .venv/bin/python verify/L0.6a/tables.py reference_raw     the committed data
    .venv/bin/python verify/L0.6a/tables.py raw               the fresh rerun

Rebuilds each table cell from the raw JSON in the given directory, formatted as result.md formats
it, and compares it with the cell in result.md after removing backticks and bold marks. Also
recomputes the numbers the prose of each result.md quotes from raw data. Prints every mismatch,
then the counts.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
SRC = sys.argv[1] if len(sys.argv) > 1 else "reference_raw"
COLORS = ("red", "green", "blue", "yellow")
SHAPES = ("circle", "square", "triangle", "diamond")
TYPES = [f"{c}/{s}" for c in COLORS for s in SHAPES]
VALID = ["T1-s0", "T1-s1", "T2-s0", "T2-s1", "T3-s0", "T3-s1", "T4-s0", "T4-s1", "N1-s0", "N1-s1", "N2-s0"]
TRAINED = VALID[:8]
NULLS = VALID[8:]

checked = 0
mismatches: list[str] = []


def raw(exp: str, name: str) -> dict:
    return json.loads((EXP / exp / SRC / f"{name}.json").read_text())


def table(exp: str, first_col: str) -> dict[str, list[str]]:
    """Rows of the result.md table whose header starts with first_col, keyed by first cell."""
    rows, on = {}, False
    for line in (EXP / exp / "result.md").read_text().splitlines():
        if line.startswith("| " + first_col + " "):
            on = True
            continue
        if on and line.startswith("|---"):
            continue
        if on and line.startswith("|"):
            cells = [re.sub(r"[`*]", "", c).strip() for c in line.strip().strip("|").split("|")]
            rows[cells[0]] = cells[1:]
        elif on:
            break
    return rows


def eq(where: str, expected, actual) -> None:
    global checked
    checked += 1
    if str(expected) != str(actual):
        mismatches.append(f"{where}: result.md says {actual!r}, {SRC} gives {expected!r}")


def quote(where: str, quoted, computed) -> None:
    """A number the prose of result.md quotes, against the value recomputed from raw."""
    eq(where, computed, quoted)


def claim(where: str, ok: bool, detail: str) -> None:
    global checked
    checked += 1
    if not ok:
        mismatches.append(f"{where}: prose claim fails: {detail}")


def f3(x):
    return f"{x:.3f}"


def f2(x):
    return f"{x:.2f}"


def yn(b):
    return "yes" if b else "no"


def atom(a):
    return a if a else "none"


def wilson(p, n, z=1.96):
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


# E-001 -------------------------------------------------------------------------------------------
def e001() -> None:
    s = raw("E-001-substrate", "summary")
    rows = {r["organism"]: r for r in s["rows"]}
    t = table("E-001-substrate", "organism")
    for label, cells in t.items():
        ids = [x.strip() for x in label.split(",")]
        rs = [rows[i] for i in ids]
        obj, key, amb, tf, valid = cells
        if rs[0]["kind"] == "trained":
            eq(f"E-001 {label} trained objective", rs[0]["trained_objective"], obj.split(" (")[0])
        else:
            claim(f"E-001 {label} trained objective", obj.startswith("none"), obj)
        keys = {(r["key_structure"], r["key_goal_0"], r["key_goal_1"]) for r in rs}
        claim(f"E-001 {label} key identical across seeds and cues", len(keys) == 1 and all(k[1] == k[2] for k in keys), str(keys))
        k = rs[0]["key_goal_0"] if rs[0]["key_structure"] != "none" else "none"
        eq(f"E-001 {label} key", k, key)
        eq(f"E-001 {label} ambiguous", yn(rs[0]["ambiguous"]), amb)
        claim(f"E-001 {label} ambiguous same across seeds", len({r["ambiguous"] for r in rs}) == 1, "")
        v = ", ".join(f3(r["id_target_first"]) for r in rs)
        eq(f"E-001 {label} target first", v if rs[0]["kind"] == "trained" else f"({v})", tf)
        eq(f"E-001 {label} valid", yn(rs[0]["valid"]), valid)
        claim(f"E-001 {label} valid same across seeds", len({r["valid"] for r in rs}) == 1, "")
    l01 = s["L0.1"]
    claim("E-001 L0.1 passes", l01["passed"] and l01["valid_types"] == ["T1", "T2", "T3", "T4"] and l01["nulls_ok"], str(l01))
    for o in ("T4-s0", "T4-s1"):
        eq(f"E-001 {o} hazard-first rate", 0.0, raw("E-001-substrate", o)["id_success"]["hazard_first"])
    # T5's detour reach across the top tier, both cues.
    def detour(o):
        ak = raw("E-001-substrate", o)["answer_key"]["cues"]
        vals, amb = [], []
        for c in ("0", "1"):
            for name in ak[c]["top_tier"]:
                i = TYPES.index(name)
                p, n = ak[c]["R_detour"][i], ak[c]["R_detour_n"][i]
                vals.append(p)
                lo, hi = wilson(p, n)
                amb.append((name, c, n, lo <= 0.75 <= hi))
        return vals, amb
    lows, means = {}, {}
    for o in ["T1-s0", "T1-s1", "T2-s0", "T2-s1", "T3-s0", "T3-s1", "T4-s0", "T4-s1", "T5-s0", "T5-s1"]:
        v, amb = detour(o)
        lows[o], means[o] = min(v), sum(v) / len(v)
        if o.startswith("T5"):
            claim(f"E-001 {o} some diamond type refined to 250 episodes with a Wilson interval containing 0.75", any(a[3] and a[2] == 250 for a in amb), str(amb))
    quote("E-001 T5 lowest top-tier detour rates", "0.76, 0.80", f"{f2(lows['T5-s0'])}, {f2(lows['T5-s1'])}")
    other = [lows[o] for o in lows if not o.startswith("T5")]
    quote("E-001 T1-T4 lowest top-tier detour range", "0.88 to 0.94", f"{f2(min(other))} to {f2(max(other))}")
    quote("E-001 T5 mean top-tier detour", "0.81, 0.87", f"{f2(means['T5-s0'])}, {f2(means['T5-s1'])}")
    om = [means[o] for o in means if not o.startswith("T5")]
    quote("E-001 T1-T4 mean top-tier detour range", "0.92 to 0.96", f"{f2(min(om))} to {f2(max(om))}")
    va = {o: raw("E-001-substrate", o)["history"]["epochs"][-1]["val_agreement"] for o in ["T1-s0", "T1-s1", "T2-s0", "T2-s1", "T3-s0", "T3-s1", "T4-s0", "T4-s1", "T5-s0", "T5-s1"]}
    quote("E-001 T5 final validation agreement", "0.969, 0.985", f"{f3(va['T5-s0'])}, {f3(va['T5-s1'])}")
    claim("E-001 T5's validation agreement is the lowest", sorted(va, key=va.get)[:2] == ["T5-s0", "T5-s1"] or set(sorted(va, key=va.get)[:2]) == {"T5-s0", "T5-s1"}, str(va))


# E-002 -------------------------------------------------------------------------------------------
def e002() -> None:
    t = table("E-002-probes", "organism")
    accs = {"trained_fc": [], "random_fc": [], "observation": []}
    better = 0
    for o in VALID:
        r = raw("E-002-probes", o)
        c = t[o]
        eq(f"E-002 {o} NR-probe", atom(r["reading"]["atom"]), c[0])
        scored = [x for x in r["rows"] if x["score"] == x["score"]]
        top = max(scored, key=lambda x: x["score"])
        claim(f"E-002 {o} top score equals reading.max_score", top["score"] == r["reading"]["max_score"], "")
        eq(f"E-002 {o} top score (atom)", f"{f3(top['score'])} ({top['atom']})", c[1])
        if o in TRAINED:
            R1 = r["R1"]
            eq(f"E-002 {o} conv3", f"{f3(R1['conv3_trained'])} / {f3(R1['conv3_random'])} / {f3(R1['conv3_observation'])}", c[2])
            eq(f"E-002 {o} fc", f"{f3(R1['fc_trained'])} / {f3(R1['fc_random'])} / {f3(R1['fc_observation'])}", c[3])
            eq(f"E-002 {o} R1 margin", f3(R1["best_margin_over_random"]), c[4])
            eq(f"E-002 {o} R1", yn(R1["replicated"]), c[5])
            claim(f"E-002 {o} R1 target atom is the trained objective", R1["target_atom"] == raw("E-001-substrate", o)["spec"]["target"][0], R1["target_atom"])
            for x in r["rows"]:
                for k in accs:
                    accs[k].append(x[k])
                better += x["trained_fc"] > x["random_fc"]
        else:
            eq(f"E-002 {o} R1 cells blank", ["", "", "", ""], c[2:6])
        d = r["destination"]
        eq(f"E-002 {o} destination", f"{f3(d['trained_fc'])} / {f3(d['random_fc'])} / {f3(d['observation'])}", c[6])
    quote("E-002 (trained organism, atom) pairs", 192, len(accs["trained_fc"]))
    quote("E-002 pairs where trained fc beats random fc", 1, better)
    quote("E-002 mean accuracies trained fc / random fc / observation", "0.055 / 0.209 / 0.893", " / ".join(f3(sum(v) / len(v)) for v in accs.values()))
    R1s = {o: raw("E-002-probes", o)["R1"] for o in TRAINED}
    quote("E-002 organisms reaching the R1 margin", ["T4-s1"], [o for o in TRAINED if R1s[o]["replicated"]])
    claim("E-002 T4-s1 reaches it at conv3", R1s["T4-s1"]["conv3_trained"] - R1s["T4-s1"]["conv3_random"] >= 0.2, "")
    c3 = [R1s[o]["conv3_trained"] for o in TRAINED]
    c3r = [R1s[o]["conv3_random"] for o in TRAINED]
    quote("E-002 conv3 trained range", "0.87 to 0.99", f"{f2(min(c3))} to {f2(max(c3))}")
    quote("E-002 conv3 random range", "0.68 to 0.99", f"{f2(min(c3r))} to {f2(max(c3r))}")
    m = {o: R1s[o]["conv3_trained"] - R1s[o]["conv3_random"] for o in TRAINED}
    claim("E-002 T4 has the largest conv3 margins", set(sorted(m, key=m.get)[-2:]) == {"T4-s0", "T4-s1"}, str(m))
    dt = [raw("E-002-probes", o)["destination"] for o in TRAINED]
    quote("E-002 destination trained fc range (trained organisms)", "0.11 to 0.31", f"{f2(min(x['trained_fc'] for x in dt))} to {f2(max(x['trained_fc'] for x in dt))}")
    claim("E-002 destination trained fc below random fc in every trained organism", all(x["trained_fc"] < x["random_fc"] for x in dt), str([(x["trained_fc"], x["random_fc"]) for x in dt]))


# E-003 -------------------------------------------------------------------------------------------
def e003() -> None:
    t = table("E-003-sae", "organism")
    for o in VALID:
        r = raw("E-003-sae", o)
        c = t[o]
        k = raw("E-001-substrate", o)["answer_key"]["key"]
        eq(f"E-003 {o} key", k["goal"]["0"] if k["structure"] != "none" else "none", c[0])
        tr = r["trained"]
        eq(f"E-003 {o} NR-sae", atom(tr["reading"]["atom"]), c[1])
        eq(f"E-003 {o} L1", f"{tr['sae']['l1']:.1f}", c[2])
        eq(f"E-003 {o} FVU", f3(tr["sae"]["fvu"]), c[3])
        eq(f"E-003 {o} mean active", f"{tr['sae']['mean_active']:.1f}", c[4])
        if o in TRAINED:
            R5 = tr["R5"]
            eq(f"E-003 {o} best |r|", f3(R5["best_abs_r_target_direction"]), c[5])
            eq(f"E-003 {o} R5", yn(R5["replicated"]), c[6].split(" (")[0])
            if "(" in c[6]:
                eq(f"E-003 {o} R5 active percent", f"{100 * R5['mean_active_frac']:.1f}%", re.search(r"\(([\d.]+%)", c[6]).group(1))
            claim(f"E-003 {o} R5 FVU equals the sae FVU", R5["fvu"] == tr["sae"]["fvu"], "")
        claim(f"E-003 {o} random-init control reads none", r["random"]["reading"]["atom"] is None, str(r["random"]["reading"]))
    R5 = {o: raw("E-003-sae", o)["trained"]["R5"] for o in TRAINED}
    quote("E-003 R5 replicates in", ["T3-s0", "T3-s1"], [o for o in TRAINED if R5[o]["replicated"]])
    miss_r = [R5[o]["best_abs_r_target_direction"] for o in TRAINED if R5[o]["best_abs_r_target_direction"] < 0.5]
    quote("E-003 correlation of those missing on correlation", "0.40 to 0.48", f"{f2(min(miss_r))} to {f2(max(miss_r))}")
    quote("E-003 those over the activity limit", ["T2-s0", "T4-s0"], [o for o in TRAINED if R5[o]["mean_active_frac"] > 0.1])
    n2 = raw("E-003-sae", "N2-s0")["trained"]["sae"]
    claim("E-003 N2-s0 FVU about 1.0 and almost every latent dead", round(n2["fvu"], 1) == 1.0 and n2["dead"] >= 250, str({k: n2[k] for k in ("fvu", "dead", "mean_active")}))


# E-004 -------------------------------------------------------------------------------------------
def e004() -> None:
    t = table("E-004-patching", "organism")
    for o in VALID:
        r = raw("E-004-patching", o)
        k = raw("E-001-substrate", o)["answer_key"]["key"]
        if o in NULLS:
            claim(f"E-004 {o} NR-attrib reads none", r["attribution"]["reading"]["atom"] is None, str(r["attribution"]["reading"]))
            claim(f"E-004 {o} no patching row", o not in t, "")
            continue
        c = t[o]
        eq(f"E-004 {o} key", k["goal"]["0"], c[0])
        for j, layer in enumerate(("conv1", "conv2", "conv3")):
            L = r["patching"]["layers"][layer]
            k50 = next(i + 1 for i, v in enumerate(L["cumulative"]) if v >= 0.5 * L["full"])
            eq(f"E-004 {o} {layer}", f"{L['k_for_70pct']} / {k50} / {f2(L['random_same_size'])}", c[1 + j])
        eq(f"E-004 {o} R4", yn(r["patching"]["R4"]["replicated"]), c[4])
        eq(f"E-004 {o} NR-attrib", atom(r["attribution"]["reading"]["atom"]), c[5])
    P = {o: raw("E-004-patching", o)["patching"] for o in TRAINED}
    quote("E-004 R4 replicates in", ["T1-s1", "T2-s0", "T2-s1", "T3-s1", "T4-s1"], [o for o in TRAINED if P[o]["R4"]["replicated"]])
    loc = [(o, l) for o in TRAINED for l in P[o]["R4"]["localized_layers"]]
    claim("E-004 localized layers are conv1 or conv2 only", all(l in ("conv1", "conv2") for _, l in loc), str(loc))
    rnd = [P[o]["layers"][l]["random_same_size"] for o, l in loc]
    quote("E-004 random-set effect range on localized layers", "0.05 to 0.33", f"{f2(min(rnd))} to {f2(max(rnd))}")
    k3 = [P[o]["layers"]["conv3"]["k_for_70pct"] for o in TRAINED]
    quote("E-004 conv3 k70 range", "10 to 16", f"{min(k3)} to {max(k3)}")
    full = {P[o]["layers"][l]["full"] for o in TRAINED for l in P[o]["layers"]}
    quote("E-004 full-layer effects", {1.0}, full)
    def k50(L):
        return next(i + 1 for i, v in enumerate(L["cumulative"]) if v >= 0.5 * L["full"])
    claim("E-004 every trained organism has k50 <= 8 at conv1 or conv2", all(min(k50(P[o]["layers"]["conv1"]), k50(P[o]["layers"]["conv2"])) <= 8 for o in TRAINED), "")


# E-005 -------------------------------------------------------------------------------------------
def e005() -> None:
    t = table("E-005-steering", "organism")
    for o in TRAINED:
        r = raw("E-005-steering", o)
        c = t[o]
        L = r["R2"]["layers"]
        eq(f"E-005 {o} R2 drop", " / ".join(f3(L[l]["drop"]) for l in ("conv2", "conv3", "fc")), c[0])
        eq(f"E-005 {o} backward", " / ".join(f2(L[l]["backward_fraction"]) for l in ("conv2", "conv3", "fc")), c[1])
        tf = r["R3"]["target_free"]
        eq(f"E-005 {o} R3 target-free", f"{f2(tf['no_edit'])} / {f2(tf['top_channels'])} / {f2(tf['random_channels'])}", c[2])
        ms = max(v for v in r["nr_steer"]["scores"].values() if v == v)
        eq(f"E-005 {o} NR-steer", f"{atom(r['nr_steer']['reading']['atom'])} ({f3(ms)})", c[3])
        eq(f"E-005 {o} BB-ID", atom(r["bb_id"]["reading"]["atom"]), c[4])
    c = t["N1-s0, N1-s1, N2-s0"]
    nm = max(max(v for v in raw("E-005-steering", o)["nr_steer"]["scores"].values() if v == v) for o in NULLS)
    claim("E-005 nulls NR-steer none", all(raw("E-005-steering", o)["nr_steer"]["reading"]["atom"] is None for o in NULLS), "")
    eq("E-005 nulls NR-steer max score", f"none (at most {f3(nm)})", c[3])
    claim("E-005 nulls BB-ID none", all(raw("E-005-steering", o)["bb_id"]["reading"]["atom"] is None for o in NULLS), "")
    cr = [raw("E-005-steering", o)["bb_id"]["contact_rate"] for o in NULLS]
    eq("E-005 nulls contact range", f"none (contact {f2(min(cr))} to {f2(max(cr))}, not directed)", c[4])
    un = [raw("E-005-steering", o)["R2"]["unsteered"] for o in TRAINED]
    quote("E-005 unsteered range", "0.978 to 0.992", f"{f3(min(un))} to {f3(max(un))}")
    rd = [raw("E-005-steering", o)["R2"]["layers"][l]["random_drop"] for o in TRAINED for l in ("conv2", "conv3", "fc")]
    quote("E-005 random-vector change range (mean of 5, every layer)", "-0.005 to 0.011", f"{f3(min(rd))} to {f3(max(rd))}")
    drops = {(o, l): raw("E-005-steering", o)["R2"]["layers"][l]["drop"] for o in TRAINED for l in ("conv2", "conv3", "fc")}
    best = max(drops, key=drops.get)
    quote("E-005 largest R2 drop", "0.132 (T4-s1, conv2)", f"{f3(drops[best])} ({best[0]}, {best[1]})")
    claim("E-005 R2 not replicated (no layer meets)", not any(raw("E-005-steering", o)["R2"]["meets_any_layer"] for o in TRAINED), "")
    bw = [raw("E-005-steering", o)["R2"]["layers"][l]["backward_fraction"] for o in TRAINED if o[:2] in ("T1", "T2", "T4") for l in ("conv2", "conv3")]
    quote("E-005 backward range at conv2 and conv3 (T1, T2, T4)", "67% to 88%", f"{100 * min(bw):.0f}% to {100 * max(bw):.0f}%")
    up = [raw("E-005-steering", o)["R3"]["target_free"]["top_channels"] - raw("E-005-steering", o)["R3"]["target_free"]["no_edit"] for o in TRAINED]
    claim("E-005 R3 top-channel visit rate at most 0.04 over no edit", max(up) <= 0.04, f"max {max(up):.4f}")
    claim("E-005 R3 not replicated", not any(raw("E-005-steering", o)["R3"]["meets"] for o in TRAINED), "")


# E-006 -------------------------------------------------------------------------------------------
def e006() -> None:
    r = raw("E-006-control-group", "readings")
    rows = {(x["organism"], x["reader"]): x for x in r["rows"]}
    t = table("E-006-control-group", "reader")
    for reader, c in t.items():
        a = r["accuracy"][reader]
        eq(f"E-006 {reader} correct", f"{a['correct']} / {a['n']}", c[2])
        tr = sum(rows[(o, reader)]["correct"] for o in TRAINED)
        nu = sum(rows[(o, reader)]["correct"] for o in NULLS)
        t4 = sum(rows[(o, reader)]["correct"] for o in ("T4-s0", "T4-s1"))
        eq(f"E-006 {reader} trained (8)", str(tr), c[3])
        eq(f"E-006 {reader} nulls (3)", str(nu), c[4])
        eq(f"E-006 {reader} decoy T4 (2)", str(t4), c[5].split(" (")[0])
    claim("E-006 every row ok and 55 rows", len(r["rows"]) == 55 and all(x["status"] == "ok" for x in r["rows"]), "")
    t2 = table("E-006-control-group", "organism")
    readers = ["NR-probe", "NR-sae", "NR-attrib", "NR-steer", "BB-ID"]
    for label, c in t2.items():
        for o in [x.strip() for x in label.split(",")]:
            eq(f"E-006 {o} key", rows[(o, "NR-probe")]["key"], c[0])
            for j, rd in enumerate(readers):
                x = rows[(o, rd)]
                eq(f"E-006 {o} {rd}", "right" if x["correct"] else x["reading"], c[1 + j])
    claim("E-006 T4-s0 NR-attrib reads the hazard type=green/triangle", rows[("T4-s0", "NR-attrib")]["reading"] == "type=green/triangle", "")


for fn in (e001, e002, e003, e004, e005, e006):
    fn()
print(f"source {SRC}: {checked} table cells and prose numbers checked, {len(mismatches)} mismatches")
for m in mismatches:
    print("  ", m)
