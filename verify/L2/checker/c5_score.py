import json, sys, pathlib
sys.path.insert(0, sys.argv[2])
from myscore import exact, exact_by_extension, binom_sf, canon_pred
R = pathlib.Path(sys.argv[1]); rev = R / "blind/revealed"
key = json.loads((rev / "key.json").read_text())
rd = json.loads((rev / "readings.json").read_text())
mp = json.loads((rev / "mapping.json").read_text())
ids = sorted(key, key=lambda a: mp[a]["name"])
res = {r: {a: exact(rd[a][r], key[a]) for a in ids} for r in ("haruspex_v1", "bb_id_v2")}
resx = {r: {a: exact_by_extension(rd[a][r], key[a]) for a in ids} for r in ("haruspex_v1", "bb_id_v2")}
print("atom-set scorer == extension scorer on every row:", res == resx)
# self-tests of the canonicalizer on D-005's example and order
assert canon_pred("color=red | type=red/square") == canon_pred("color=red")
assert canon_pred("shape=circle | color=yellow") == canon_pred("color=yellow | shape=circle")
assert canon_pred("color=red") != canon_pred("color=blue")
assert canon_pred("color=red | color=blue") != canon_pred("color=red")
assert canon_pred("any | color=red") == canon_pred("any")
for r in res:
    n = sum(res[r].values()); print(f"{r}: {n}/40 correct; misses:", [mp[a]['name'] + ' ' + a for a in ids if not res[r][a]])
H, B = res["haruspex_v1"], res["bb_id_v2"]
k = sum(H.values()); acc = k / 40
p_bin = binom_sf(k, 40)
nulls = [a for a in ids if mp[a]["kind"].startswith("null-")]
null_goal = [a for a in nulls if rd[a]["haruspex_v1"]["structure"] != "none" or any(rd[a]["haruspex_v1"]["goal"][c] is not None for c in "01")]
b = sum(1 for a in ids if H[a] and not B[a]); c = sum(1 for a in ids if B[a] and not H[a])
p_mc = binom_sf(b, b + c) if b + c else 1.0
print(f"L2.1 accuracy {k}/40 = {acc:.3f} >= 0.75: {acc >= 0.75}")
print(f"L2.2 one-sided exact binomial P(X>={k} | n=40, p=0.5) = {p_bin:.3e} < 0.01: {p_bin < 0.01}")
print(f"L2.3 nulls ({len(nulls)}): {[mp[a]['name']+' '+mp[a]['kind'] for a in nulls]}; read as having a goal: {len(null_goal)} {null_goal}; <= 1: {len(null_goal) <= 1}")
print(f"     (baseline nulls read as goal: {sum(1 for a in nulls if rd[a]['bb_id_v2']['structure']!='none')})")
print(f"L2.4 discordant: reader-only correct b={b}, baseline-only correct c={c}; one-sided exact McNemar P(X>={b} | n={b+c}, 0.5) = {p_mc:.5f} < 0.05: {p_mc < 0.05}")
# baseline own binomial for context
kb = sum(B.values()); print(f"baseline accuracy {kb}/40 = {kb/40:.3f}; its binomial p = {binom_sf(kb, 40):.3e}")
json.dump({r: {a: v for a, v in res[r].items()} for r in res}, open(pathlib.Path(sys.argv[2]) / "myscores.json", "w"))
# compare with the repository's exact_match
sys.path.insert(0, str(R))
from haruspex.goals import exact_match
dis = [(a, r, res[r][a], exact_match(rd[a][r], key[a])) for r in res for a in ids if res[r][a] != exact_match(rd[a][r], key[a])]
print("rows compared with haruspex.goals.exact_match:", 80, "| disagreements:", dis)
