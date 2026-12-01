import json, sys, pathlib, re, collections
sys.path.insert(0, sys.argv[2])
from myscore import exact, binom_sf
R = pathlib.Path(sys.argv[1])

def n_atoms(p): return len([a for a in re.split(r"[&|]", p) if a.strip()])
def is_region(p): return n_atoms(p) == 1 and p.strip().startswith("region=")

def pick(ties, fallback, rule, log):
    if not ties:
        log["fallback"] += 1; return fallback
    if len(ties) == 1:
        log["single"] += 1; return ties[0]
    log["multi"] += 1
    if rule == "B":
        regs = [p for p in ties if is_region(p)]
        if len(regs) > 1: log["several_regions"] += 1
        if regs: return max(regs)
    return max(ties, key=lambda p: (n_atoms(p), p))

def structure(g0, g1):
    if g0 is None and g1 is None: return "none"
    if g0 != g1: return "context"
    return "multiple" if n_atoms(g0) >= 2 else "single"

def apply(bb, rule, log):
    ties = bb.get("ties") or {}
    g = {c: pick(ties.get(c), bb["goal"][c], rule, log) for c in ("0", "1")}
    return {"structure": structure(g["0"], g["1"]), "goal": g}

def run(name, items):
    """items: list of (label, key, bb_reading, hx_reading)"""
    print(f"== {name}: {len(items)} organisms")
    tally = {}
    for rule in ("A", "B"):
        log = collections.Counter(); ok = []; rows = []
        for label, key, bb, hx in items:
            r = apply(bb, rule, log)
            m = exact(r, key); ok.append(m)
            if not m: rows.append((label, (r["structure"], r["goal"]["0"], r["goal"]["1"]), (key["structure"], key["goal"]["0"], key["goal"]["1"])))
        k = sum(ok); tally[rule] = ok
        print(f" rule {rule}: {k}/{len(items)} = {k/len(items):.3f}  binomial p(acc<=0.5) = {binom_sf(k, len(items)):.3e}  cue decisions {dict(log)}")
        for row in rows: print("   miss", row[0], "rule:", row[1], "key:", row[2])
    hx = [exact(h, key) for _, key, _, h in items]; bbs = [exact(b, key) for _, key, b, _ in items]
    print(f" for reference on the same rows: haruspex_v1 {sum(hx)}/{len(items)}, bb_id_v2 {sum(bbs)}/{len(items)}")
    for rule in ("A", "B"):
        b = sum(1 for h, r in zip(hx, tally[rule]) if h and not r); c = sum(1 for h, r in zip(hx, tally[rule]) if r and not h)
        print(f"   haruspex vs rule {rule}: haruspex-only correct {b}, rule-only correct {c}, one-sided exact McNemar p = {binom_sf(b, b + c) if b + c else 1.0:.4f}")
    return tally

# Level 2
rev = R / "blind/revealed"
key = json.loads((rev / "key.json").read_text()); mp = json.loads((rev / "mapping.json").read_text())
items = []
for aid in sorted(key, key=lambda a: mp[a]["name"]):
    f = json.loads((R / "experiments/E-013-s2-read/readings" / f"{aid}.json").read_text())["readings"]
    items.append((f"{mp[aid]['name']} {aid} {mp[aid]['kind']}", key[aid], f["bb_id_v2"], f["haruspex_v1"]))
run("Level 2 (S2)", items)

# Level 1
members = json.loads((R / "experiments/E-010-s1test/raw/members.json").read_text())["members"]
items1 = []
for org, m in sorted(members.items()):
    k = json.loads((R / "experiments/E-010-s1test/raw" / f"{m['member']}.json").read_text())
    assert k["organism"] == m["member"]
    rdf = json.loads((R / "experiments/E-011-level1/raw/readings" / f"{org}.json").read_text())
    assert rdf["member"] == m["member"], (org, rdf["member"], m["member"])
    items1.append((f"{org} {m['member']}", k["answer_key"]["key"], rdf["readings"]["bb_id_v2"], rdf["readings"]["haruspex_v1"]))
print("level 1 keys ambiguous flags:", [m for m in members if json.loads((R / 'experiments/E-010-s1test/raw' / f"{members[m]['member']}.json").read_text())['answer_key']['ambiguous']])
print("level 1 reading files not in members:", sorted({p.stem for p in (R / 'experiments/E-011-level1/raw/readings').glob('*.json')} - set(members)))
run("Level 1 (S1-test)", items1)
