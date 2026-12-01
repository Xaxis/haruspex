import json, sys, pathlib, datetime as dt, collections
R = pathlib.Path(sys.argv[1])
E = R / "experiments/E-013-s2-read"
canon = json.loads((R / "blind/revealed/readings.json").read_text())
COMMIT = "f8fcbf5ab4c362386e1282b2b55560a76586d8f7"
push_commit = dt.datetime(2026, 12, 1, 7, 33, 1, tzinfo=dt.timezone.utc)   # from the activity API
lock_commit_time = dt.datetime(2026, 12, 1, 7, 58, 45, tzinfo=dt.timezone.utc)  # 44fa4eb author/commit date
diffs, field_sets, run_issues, starts, ends = [], collections.Counter(), [], [], []
for aid, rd in sorted(canon.items()):
    f = json.loads((E / "readings" / f"{aid}.json").read_text())
    assert f["id"] == aid
    field_sets[tuple(sorted(rd))] += 1
    for reader, cr in rd.items():
        field_sets[(reader, tuple(sorted(cr)))] += 1
        fr = f["readings"][reader]
        for k in cr:
            if cr[k] != fr.get(k): diffs.append((aid, reader, k, cr[k], fr.get(k)))
        # anything in the per-organism file's scored fields not in canonical?
        for k in ("structure", "goal"):
            if k not in cr: diffs.append((aid, reader, "missing " + k))
    if set(f["readings"]) != set(rd): diffs.append((aid, "reader set", sorted(f["readings"]), sorted(rd)))
    r = json.loads((E / "runs" / aid / "result.json").read_text())
    c = r["config"]
    probs = []
    if r["code"]["commit"] != COMMIT: probs.append(("commit", r["code"]["commit"]))
    if r["code"]["dirty"] or r["code"]["dirty_files"]: probs.append(("dirty", r["code"]))
    if r["status"] != "completed" or r["error"]: probs.append(("status", r["status"], r["error"]))
    if (c["reader"], c["baseline"], c["seed"], c["n_starts"], c["id"], c["prereg"]) != ("haruspex_v1", "bb_id_v2", 0, 1000, aid, "PR-005"): probs.append(("config", c))
    s = dt.datetime.strptime(r["started"], "%Y-%m-%dT%H:%M:%S%z"); e = dt.datetime.strptime(r["finished"], "%Y-%m-%dT%H:%M:%S%z")
    starts.append(s); ends.append(e)
    if not (push_commit <= s <= e <= lock_commit_time): probs.append(("time", r["started"], r["finished"]))
    if probs: run_issues.append((aid, probs))
print("organisms:", len(canon))
print("canonical field sets:", dict(field_sets))
print("canonical vs per-organism differences:", diffs)
print("run record issues:", run_issues)
print("earliest start (UTC):", min(starts).astimezone(dt.timezone.utc), "| latest finish (UTC):", max(ends).astimezone(dt.timezone.utc))
print("python/torch versions:", collections.Counter((json.loads((E/'runs'/a/'result.json').read_text())['environment']['python'], json.loads((E/'runs'/a/'result.json').read_text())['environment']['torch']) for a in canon))
