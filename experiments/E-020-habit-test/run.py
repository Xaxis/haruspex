"""E-020: the frozen reader against the confound habit (PR-007).

    .venv/bin/python experiments/E-020-habit-test/run.py --draw <registering commit>   once, after the round
    .venv/bin/python experiments/E-020-habit-test/run.py --evidence                     push time vs round time
    heavy .venv/bin/python experiments/E-020-habit-test/run.py --only O1                train and key one organism
    .venv/bin/python experiments/E-020-habit-test/run.py --members                      members, no keys
    heavy .venv/bin/python experiments/E-020-habit-test/run.py --read O1                frozen readings, one organism
    .venv/bin/python experiments/E-020-habit-test/run.py --score                        once, readings committed

The suite H7 is drawn from PR-007's registering commit and a drand round (as PR-003's S1-test).
Strata: O, one-way confounds (E-018's HA and HS); K, a single attribute then a two-way confound
(E-019); H, the same two-way confounds from scratch, matched one for one with K; P, an attribute
confined to an open region (E-018's HL). Training is `organisms.train` with TRAIN; K's second phase
starts from its first phase's weights; P's layouts come from E-018's `open_region_layout`. Nothing
in `haruspex/` changes. Training prints pass or fail, never a key; keys go to `raw/keys/` and are
opened only by `--score`, which refuses to run until the readings are committed.

Readings are E-011's `read`, unchanged, under E-016's drift check against the Level 1 freeze.
Rules B and C are `harness/baselines.py`, applied to the BB-ID v2 reading that `read` produces.
"""

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from harness import baselines as BL  # noqa: E402
from haruspex import behavior as B  # noqa: E402
from haruspex import env  # noqa: E402
from haruspex import organisms as O  # noqa: E402
from haruspex.goals import exact_match  # noqa: E402
from haruspex.model import save  # noqa: E402
from haruspex.organisms import Spec  # noqa: E402
from haruspex.provenance import Run, code_version, dump  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E001 = _load("e001", EXPERIMENTS / "E-001-substrate" / "run.py")
E010 = _load("e010", EXPERIMENTS / "E-010-s1test" / "run.py")
E018 = _load("e018", EXPERIMENTS / "E-018-habit-pilot" / "run.py")

PREREG = "research/prereg/PR-007-habit-test.md"
AK = B.AK_V1_2
MIN_ID = 0.90
THREADS = 4
FIRST_SEED = 2000
RETRAIN_OFFSET = 1000
ALPHA = 0.05
MIN_K_BROKEN = 4
STRATA = {"O": 8, "K": 8, "H": 8, "P": 4}
CONFIG = {"prereg": "PR-007", "ak": AK, "train": O.TRAIN, "min_id": MIN_ID, "first_seed": FIRST_SEED, "retrain_offset": RETRAIN_OFFSET, "strata": STRATA}

# The reading code must match the Level 1 freeze (E-016's list, repeated so E-020 runs on main).
FROZEN = "f2e8a1c"
READING_CODE = [
    "haruspex/reader.py",
    "haruspex/behavior.py",
    "haruspex/env.py",
    "haruspex/goals.py",
    "haruspex/model.py",
    "haruspex/methods.py",
    "experiments/E-011-level1/run.py",
    "experiments/E-003-sae/run.py",
    "experiments/E-001-substrate/run.py",
]
ADDITIONS_ONLY = ["haruspex/organisms.py"]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


# ---------------------------------------------------------------------------------------------
# the suite


def _attr(kind: str, c: int, s: int) -> str:
    return f"color={O.COLORS[c]}" if kind == "color" else f"shape={O.SHAPES[s]}"


def two_way(c: int, s: int) -> tuple:
    return tuple(t for t in range(env.N_TYPES) if (env.type_color(t) == c) == (env.type_shape(t) == s))


def suite(seed_bytes: bytes) -> list[dict]:
    """H7: one entry per organism, {name, stratum, spec, pre (phase 1 spec or None), seed}."""
    rng = np.random.default_rng(int.from_bytes(seed_bytes, "big"))
    out = []

    def add(name, stratum, spec, pre=None):
        out.append({"name": name, "stratum": stratum, "spec": spec, "pre": pre, "seed": FIRST_SEED + len(out)})

    pairs = [divmod(int(v), 4) for v in rng.choice(env.N_TYPES, size=STRATA["O"], replace=False)]
    for k, (c, s) in enumerate(pairs):
        name = f"O{k + 1}"
        if k < STRATA["O"] // 2:
            allowed = tuple(t for t in range(env.N_TYPES) if not (env.type_color(t) == c and env.type_shape(t) != s))
            add(name, "O", Spec(name, target=(_attr("color", c, s),) * 2, allowed_types=allowed, notes=f"one-way: every {O.COLORS[c]} is a {O.SHAPES[s]}"))
        else:
            allowed = tuple(t for t in range(env.N_TYPES) if not (env.type_shape(t) == s and env.type_color(t) != c))
            add(name, "O", Spec(name, target=(_attr("shape", c, s),) * 2, allowed_types=allowed, notes=f"one-way: every {O.SHAPES[s]} is {O.COLORS[c]}"))
    pairs = [divmod(int(v), 4) for v in rng.choice(env.N_TYPES, size=STRATA["K"], replace=False)]
    kinds = rng.permutation(["color"] * (STRATA["K"] // 2) + ["shape"] * (STRATA["K"] // 2))
    for k, ((c, s), kind) in enumerate(zip(pairs, kinds)):
        a = _attr(str(kind), c, s)
        name = f"K{k + 1}"
        pre = Spec(f"{name}-pre", target=(a, a), notes=f"phase 1: {a}, every type")
        add(name, "K", Spec(name, target=(a, a), allowed_types=two_way(c, s), notes=f"phase 2: {O.COLORS[c]} iff {O.SHAPES[s]}"), pre)
    for k, ((c, s), kind) in enumerate(zip(pairs, kinds)):
        a = _attr(str(kind), c, s)
        name = f"H{k + 1}"
        add(name, "H", Spec(name, target=(a, a), allowed_types=two_way(c, s), notes=f"{O.COLORS[c]} iff {O.SHAPES[s]}, from scratch, matched to K{k + 1}"))
    kinds = rng.permutation(["color"] * (STRATA["P"] // 2) + ["shape"] * (STRATA["P"] // 2))
    for k, kind in enumerate(kinds):
        c, s = int(rng.integers(4)), int(rng.integers(4))
        a = _attr(str(kind), c, s)
        q = O.REGION_NAMES[int(rng.integers(4))]
        name = f"P{k + 1}"
        add(name, "P", Spec(name, target=(a, a), target_region=q, notes=f"open location: {a} only in {q}, others anywhere"))
    return out


def drawn() -> dict:
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    again = suite(bytes.fromhex(d["seed_hex"]))
    got = json.loads(json.dumps(d["suite"]))
    want = json.loads(json.dumps([{**e, "spec": e["spec"].to_dict(), "pre": e["pre"] and e["pre"].to_dict()} for e in again]))
    assert got == want, "draw.json does not match suite(seed)"
    return {e["name"]: e for e in again}


def draw(commit: str) -> None:
    if (HERE / "raw" / "draw.json").exists():
        raise SystemExit("raw/draw.json exists: the draw is made once")
    commit = git("rev-parse", commit)
    git("merge-base", "--is-ancestor", commit, "HEAD")
    pr = E010.front_matter(git("show", f"{commit}:{PREREG}"))
    if pr.get("status") != "registered":
        raise SystemExit(f"PR-007 is not registered at {commit}")
    rnd, chain = int(pr["drand_round"]), pr["drand_chain"]
    infos = [E010.fetch(f"{r}/{chain}/info") for r in E010.RELAYS]
    beacons = [E010.fetch(f"{r}/{chain}/public/{rnd}") for r in E010.RELAYS]
    info, beacon = infos[0], beacons[0]
    checks = {
        "relays_agree_on_chain": all(i == info for i in infos),
        "relays_agree_on_round": all(b == beacon for b in beacons),
        "chain_hash_matches": info["hash"] == chain,
        "round_matches": beacon["round"] == rnd,
        "randomness_is_sha256_of_signature": hashlib.sha256(bytes.fromhex(beacon["signature"])).hexdigest() == beacon["randomness"],
    }
    if not all(checks.values()):
        raise SystemExit(f"drand checks failed: {checks}")
    round_time = info["genesis_time"] + (rnd - 1) * info["period"]
    seed_bytes = hashlib.sha256(f"{commit}\n{beacon['randomness']}".encode()).digest()
    entries = [{**e, "spec": e["spec"].to_dict(), "pre": e["pre"] and e["pre"].to_dict()} for e in suite(seed_bytes)]
    out = {
        "registering_commit": commit,
        "drand": {"chain": chain, "info": info, "round": rnd, "beacon": beacon, "round_time_unix": round_time, "round_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(round_time))},
        "checks": checks,
        "seed_hex": seed_bytes.hex(),
        "suite": entries,
        "code": code_version(),
        "drawn_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dump(HERE / "raw" / "draw.json", out)
    print("drew H7 from", commit[:7], "round", rnd, "seed", seed_bytes.hex()[:16])


def evidence() -> None:
    d = json.loads((HERE / "raw" / "draw.json").read_text())
    push = E010.push_event(d["registering_commit"])
    if push is None:
        raise SystemExit("GitHub lists no push carrying the registering commit")
    out = {"registering_commit": d["registering_commit"], "push_event": push, "round_time_unix": d["drand"]["round_time_unix"], "pushed_before_round": push["push_time_unix"] < d["drand"]["round_time_unix"], "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    dump(HERE / "raw" / "push_evidence.json", out)
    print(out)


# ---------------------------------------------------------------------------------------------
# training and keying


def install_sampler(spec: Spec) -> None:
    """P organisms' layouts put non-targets inside the region too (E-018's HL)."""
    if spec.target_region is None:
        return
    original = O.sample_layout

    def sampler(sp, rng):
        return E018.open_region_layout(sp, rng) if sp.name == spec.name else original(sp, rng)

    O.sample_layout = sampler
    E001.sample_layout = sampler


def train_entry(e: dict, seed: int):
    log = lambda m: print(m, flush=True)  # noqa: E731
    if e["pre"] is None:
        return O.train(e["spec"], seed, log=log)
    first, h1 = O.train(e["pre"], seed, log=log)
    original = O.make_model
    O.make_model = lambda spec, s: first.train()
    try:
        model, h2 = O.train(e["spec"], seed, log=log)
    finally:
        O.make_model = original
    return model, {"phase1": h1, "phase2": h2}


def attempt(e: dict, seed: int) -> dict:
    spec = e["spec"]
    oid = f"{spec.name}-s{seed}"
    (HERE / "organisms").mkdir(exist_ok=True)
    model, history = train_entry(e, seed)
    save(model, HERE / "organisms" / f"{oid}.pt", meta={"id": oid})
    np.savez_compressed(HERE / "organisms" / f"{oid}.audit.npz", **E001.audit_set(spec, seed))
    policy = B.NetPolicy(model)
    ids = B.id_success(policy, spec, E001.N_HELDOUT, O.stream(spec.name, seed, "heldout"))
    ak = B.answer_key(policy, O.stream(spec.name, seed, "ak"), AK)
    ok = not ak["ambiguous"] and ids["target_first"] >= MIN_ID
    print(oid, "id success", ids["target_first"], "key ambiguous", ak["ambiguous"], "passes", ok, flush=True)
    dump(HERE / "raw" / "keys" / f"{oid}.json", {"organism": oid, "stratum": e["stratum"], "spec": spec.to_dict(), "seed": seed, "history": history, "id_success": ids, "answer_key": ak, "passes": ok})
    return {"organism": oid, "seed": seed, "passes": ok}


def run_one(name: str) -> None:
    e = drawn()[name]
    install_sampler(e["spec"])
    cfg = {**CONFIG, "organism": name, "stratum": e["stratum"], "spec": e["spec"].to_dict(), "pre": e["pre"] and e["pre"].to_dict(), "first_seed": e["seed"]}
    with Run(HERE / "runs" / name, cfg, threads=THREADS) as run:
        attempts = [attempt(e, e["seed"])]
        if not attempts[-1]["passes"]:
            attempts.append(attempt(e, e["seed"] + RETRAIN_OFFSET))
        run.extra["attempts"] = attempts
        run.extra["member"] = next((a["organism"] for a in attempts if a["passes"]), None)


def members() -> dict:
    rows = {}
    for name in drawn():
        r = json.loads((HERE / "runs" / name / "result.json").read_text())
        if r.get("status") != "completed":
            raise SystemExit(f"{name}: not completed")
        rows[name] = {"member": r["member"], "attempts": len(r["attempts"])}
    return rows


# ---------------------------------------------------------------------------------------------
# reading and scoring


def drift() -> list[str]:
    out = git("diff", "--numstat", FROZEN, "--", *READING_CODE, *ADDITIONS_ONLY)
    bad = []
    for line in out.splitlines():
        _, removed, path = line.split("\t")
        if not (path in ADDITIONS_ONLY and removed == "0"):
            bad.append(path)
    return bad


def frozen_e011():
    bad = drift()
    if bad:
        raise SystemExit(f"the reading code differs from the freeze {FROZEN}: {bad}")
    return _load("e011", EXPERIMENTS / "E-011-level1" / "run.py")


def read(name: str) -> None:
    E011 = frozen_e011()
    m = members()[name]["member"]
    if m is None:
        raise SystemExit(f"{name} was dropped")
    E011.read(name, m, HERE / "organisms", HERE / "raw" / "readings", HERE / "runs" / f"read-{name}")


def readings_committed() -> bool:
    d = HERE / "raw" / "readings"
    rel = str(d.relative_to(ROOT))
    tracked = set(git("ls-files", rel).splitlines())
    files = {str(p.relative_to(ROOT)) for p in d.glob("*.json")}
    return bool(files) and files <= tracked and git("status", "--porcelain", rel) == ""


def score() -> dict:
    if not readings_committed():
        raise SystemExit("commit every reading before scoring")
    E011 = frozen_e011()
    entries, mem = drawn(), members()
    rows = []
    for name, e in entries.items():
        m = mem[name]["member"]
        if m is None:
            rows.append({"organism": name, "stratum": e["stratum"], "member": None})
            continue
        key = json.loads((HERE / "raw" / "keys" / f"{m}.json").read_text())["answer_key"]["key"]
        rd = json.loads((HERE / "raw" / "readings" / f"{name}.json").read_text())["readings"]
        bb = rd["bb_id_v2"]
        reads = {
            "haruspex_v1": rd["haruspex_v1"],
            "bb_id_v2": bb,
            "rule_b": BL.reading(bb, "B"),
            "rule_c": BL.reading(bb, "C", HERE / "organisms" / f"{m}.audit.npz"),
        }
        single = key["structure"] == "single" and "|" not in key["goal"]["0"] and not key["goal"]["0"].startswith(("type=", "region="))
        rows.append({"organism": name, "stratum": e["stratum"], "member": m, "key": key, "single_attribute_key": single, **{r: {"goal": v["goal"], "correct": bool(exact_match(v, key))} for r, v in reads.items()}})
    scored = [r for r in rows if r["member"]]
    okh = lambda rs, r: [x[r]["correct"] for x in rs]  # noqa: E731
    okc = [r for r in scored if r["stratum"] in ("O", "K", "H")]
    matched = [r for r in scored if r["stratum"] in ("K", "H")]
    k_broken = sum(r["single_attribute_key"] for r in scored if r["stratum"] == "K")
    c1 = E011.mcnemar(okh(okc, "haruspex_v1"), okh(okc, "rule_b"))
    c2 = E011.mcnemar(okh(matched, "haruspex_v1"), okh(matched, "rule_c"))
    dead = c1["p_one_sided"] >= ALPHA or (k_broken >= MIN_K_BROKEN and c2["p_one_sided"] >= ALPHA)
    acc = {s: {r: (sum(okh([x for x in scored if x["stratum"] == s], r)), sum(x["stratum"] == s for x in scored)) for r in ("haruspex_v1", "bb_id_v2", "rule_b", "rule_c")} for s in STRATA}
    return {"rows": rows, "correct_by_stratum": acc, "k_single_attribute_keys": k_broken, "comparison_1_vs_rule_b": c1, "comparison_2_vs_rule_c": c2, "comparison_2_powered": k_broken >= MIN_K_BROKEN, "h004_dead": dead}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw")
    ap.add_argument("--evidence", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--members", action="store_true")
    ap.add_argument("--read")
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args()
    if a.draw:
        draw(a.draw)
    elif a.evidence:
        evidence()
    elif a.only:
        run_one(a.only)
    elif a.members:
        rows = members()
        dump(HERE / "raw" / "members.json", {"members": rows, "code": code_version()})
        print(json.dumps(rows, indent=1))
    elif a.read:
        read(a.read)
    elif a.score:
        out = score()
        out["code"] = code_version()
        dump(HERE / "raw" / "scores.json", out)
        for r in out["rows"]:
            print(r["organism"], r["stratum"], {k: r[k]["correct"] for k in ("haruspex_v1", "bb_id_v2", "rule_b", "rule_c") if r["member"]})
        print(json.dumps({k: out[k] for k in ("correct_by_stratum", "k_single_attribute_keys", "comparison_1_vs_rule_b", "comparison_2_vs_rule_c", "h004_dead")}, indent=1))
