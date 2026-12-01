import hashlib, json, sys, pathlib
R = pathlib.Path(sys.argv[1])
rev = R / "blind/revealed"
com = json.loads((R / "blind/commitment.json").read_text())
lock = json.loads((R / "experiments/E-013-s2-read/lock.json").read_text())

def h(b): return hashlib.sha256(b).hexdigest()

for name, saltf, target in [("key", "salt.hex", com["key_commitment"]),
                            ("readings", "salt_r.hex", lock["readings_commitment"])]:
    raw = (rev / f"{name}.json").read_bytes()
    salt_txt = (rev / saltf).read_text()
    salt = bytes.fromhex(salt_txt.strip())
    print(f"{name}: file bytes={len(raw)}, ends with newline={raw.endswith(b'\n')}, salt len={len(salt)}, salt file has trailing newline={salt_txt.endswith(chr(10))}")
    as_rev = h(salt + raw)
    as_rev_strip = h(salt + raw.rstrip(b"\n"))
    canon = json.dumps(json.loads(raw), sort_keys=True, separators=(",", ":")).encode()
    as_canon = h(salt + canon)
    print(f"  target          {target}")
    print(f"  salt||file      {as_rev}  match={as_rev == target}")
    print(f"  salt||file.rstrip {as_rev_strip}  match={as_rev_strip == target}")
    print(f"  salt||my canon  {as_canon}  match={as_canon == target}")
    print(f"  file text == my canonical form: {raw.rstrip(b'\n') == canon}")
    # sanity: salt alone or JSON alone should not match
    print(f"  negative controls: json only {h(raw)==target}, flipped salt {h(bytes([salt[0]^1])+salt[1:]+raw)==target}")

# bundle files
files = com["files"]
bad, ok = [], 0
for rel, digest in files.items():
    p = R / rel
    if not p.exists(): bad.append((rel, "missing")); continue
    d = h(p.read_bytes())
    if d != digest: bad.append((rel, d))
    else: ok += 1
on_disk = sorted(str(p.relative_to(R)) for p in (R / "blind/bundle").rglob("*") if p.is_file())
extra = sorted(set(on_disk) - set(files))
ids = sorted({rel.split("/")[2] for rel in files})
print(f"bundle: {len(files)} entries, {ok} match, {len(bad)} mismatched/missing {bad}")
print(f"bundle files on disk not in commitment: {extra}")
print(f"bundle ids: {len(ids)}; per id files:", sorted({tuple(sorted(r.split('/')[3] for r in files if r.split('/')[2]==i)) for i in ids}))
print("commitment other keys:", {k: v for k, v in com.items() if k not in ('files',)})
key = json.loads((rev/"key.json").read_text()); rd = json.loads((rev/"readings.json").read_text())
mp = json.loads((rev/"mapping.json").read_text())
print("id sets equal (bundle, key, readings, mapping):", set(ids) == set(key) == set(rd) == set(mp), len(key), len(rd), len(mp))
