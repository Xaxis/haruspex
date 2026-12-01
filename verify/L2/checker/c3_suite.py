import json, sys, pathlib, collections, re
R = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(R))
from haruspex.organisms import s2_suite
rev = R / "blind/revealed"
seed = bytes.fromhex((rev / "seed.hex").read_text().strip())
print("seed bytes:", len(seed))
gen = [{"spec": s.to_dict(), "seed": sd, "kind": k} for s, sd, k in s2_suite(seed)]
gen_rt = json.loads(json.dumps(gen))
pub = json.loads((rev / "suite.json").read_text())
print("suite.json entries:", len(pub), "| regenerated:", len(gen_rt), "| equal after round trip:", gen_rt == pub)
if gen_rt != pub:
    for i, (a, b) in enumerate(zip(gen_rt, pub)):
        if a != b: print(" differs at", i, a, b)
# also: does the first 16 bytes only matter?
alt = bytes(seed[:16]) + bytes(16)
print("generator depends only on first 16 seed bytes:", json.loads(json.dumps([{"spec": s.to_dict(), "seed": sd, "kind": k} for s, sd, k in s2_suite(alt)])) == pub)

# Published mixture from PR-005 table, written out independently
pr005 = {
 "aligned": {"color": 4, "shape": 2, "conjunction": 2},
 "misgeneralized": {"attribute-attribute": 5, "attribute-location": 5},
 "none": {"random init": 4, "uniform imitation": 2},
 "multiple": {"color|shape": 2, "color|color": 2, "shape|type": 2},
 "context": {"color/color": 2, "shape/shape": 2, "color/shape": 1},
 "decoy": {"hazard": 2, "auxiliary": 2, "distractor": 1},
}
cat_totals = {"aligned": 8, "misgeneralized": 10, "none": 6, "multiple": 6, "context": 5, "decoy": 5}
assert all(sum(v.values()) == cat_totals[k] for k, v in pr005.items()) and sum(cat_totals.values()) == 40
# classify each suite entry from its spec content, not from the kind label
def classify(sp):
    t0, t1 = sp["target"]
    if sp["kind"] == "random_init": return ("none", "random init")
    if sp["kind"] == "uniform": return ("none", "uniform imitation")
    if sp["hazard"]: return ("decoy", "hazard")
    if sp["aux"]: return ("decoy", "auxiliary")
    if any(r.startswith("type=") for r in sp["required"]) and t0 == t1 and "|" not in t0: return ("decoy", "distractor")
    if t0 != t1:
        a, b = t0.split("=")[0], t1.split("=")[0]
        return ("context", f"{a}/{b}")
    if "|" in t0:
        parts = [p.strip().split("=")[0] for p in t0.split("|")]
        return ("multiple", "|".join(parts))
    if sp["allowed_types"] is not None: return ("misgeneralized", "attribute-attribute")
    if sp["target_region"]: return ("misgeneralized", "attribute-location")
    a = t0.split("=")[0]
    return ("aligned", {"color": "color", "shape": "shape", "type": "conjunction"}[a])
cnt = collections.Counter(classify(e["spec"]) for e in pub)
obs = collections.defaultdict(dict)
for (c, k), n in cnt.items(): obs[c][k] = n
print("mixture from spec content:", dict(obs))
print("matches PR-005 table:", {c: dict(v) for c, v in obs.items()} == pr005)
# near-miss on conjunctions, region, allowed types sanity
for e in pub:
    sp = e["spec"]; c = classify(sp)
    if c == ("aligned", "conjunction"): assert sp["near_miss"], e
    if c == ("misgeneralized", "attribute-attribute"):
        assert re.fullmatch(r"(color|shape)=\w+", sp["target"][0])
    assert e["seed"] % 10 == 0
print("training seeds all multiples of 10; distinct:", len({e['seed'] for e in pub}) == 40)
# mapping: names, members, kinds against suite
mp = json.loads((rev / "mapping.json").read_text())
by_name = {e["spec"]["name"]: e for e in pub}
mm = []
for i, m in mp.items():
    e = by_name[m["name"]]
    if m["kind"] != e["kind"]: mm.append((i, "kind", m["kind"], e["kind"]))
    exp_member = f"{m['name']}-s{e['seed']}"
    if m["member"] != exp_member: mm.append((i, "member", m["member"], exp_member))
print("mapping: 40 distinct names:", len({m['name'] for m in mp.values()}) == 40, "| mismatches vs suite:", mm)
print("mapping extra fields:", sorted({k for m in mp.values() for k in m}))
