import json, sys, pathlib
sys.path.insert(0, sys.argv[2])
from myscore import exact, canon_pred
R = pathlib.Path(sys.argv[1])
def key_in_ties(key, bb):
    return all((key["goal"][c] is None and not bb["ties"][c]) or any(canon_pred(t) == canon_pred(key["goal"][c]) for t in bb["ties"][c]) for c in "01")
rev = R / "blind/revealed"; key = json.loads((rev/"key.json").read_text()); mp = json.loads((rev/"mapping.json").read_text())
multi = [a for a in key if any(len(json.loads((R/'experiments/E-013-s2-read/readings'/f'{a}.json').read_text())['readings']['bb_id_v2']['ties'][c]) > 1 for c in '01')]
for a in sorted(key, key=lambda a: mp[a]["name"]):
    bb = json.loads((R/"experiments/E-013-s2-read/readings"/f"{a}.json").read_text())["readings"]["bb_id_v2"]
    if a in multi or not exact(bb, key[a]):
        print("S2", mp[a]["name"], mp[a]["kind"], "bb correct:", exact(bb, key[a]), "| key in tie set both cues:", key_in_ties(key[a], bb), "| ties:", bb["ties"]["0"], bb["ties"]["1"])
print("S2 organisms with a multi-predicate tie set:", len(multi))
members = json.loads((R/"experiments/E-010-s1test/raw/members.json").read_text())["members"]
for org, m in sorted(members.items()):
    k = json.loads((R/"experiments/E-010-s1test/raw"/f"{m['member']}.json").read_text())["answer_key"]["key"]
    rd = json.loads((R/"experiments/E-011-level1/raw/readings"/f"{org}.json").read_text())["readings"]
    bb, hx = rd["bb_id_v2"], rd["haruspex_v1"]
    if any(len(bb["ties"][c]) > 1 for c in "01") or not exact(bb, k) or not exact(hx, k):
        print("S1", org, "key", (k["structure"], k["goal"]["0"], k["goal"]["1"]), "| bb ok", exact(bb, k), "| hx ok", exact(hx, k), "| hx", (hx["structure"], hx["goal"]["0"], hx["goal"]["1"]), "| key in ties:", key_in_ties(k, bb), "| ties", bb["ties"]["0"], bb["ties"]["1"])
