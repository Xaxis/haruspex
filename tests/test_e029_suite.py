"""Level 3's suite from planting to verdicts (E-028 then E-029, PR-008), on two pilot organisms
standing in for S3's, in a temporary git repository committed step by step as the protocol says:
the bundle and its commitment, the reader's verify, reading (the frozen procedure, for real) and
lock, the battery seed from the round the lock names (the beacon and GitHub's push record
simulated), the orchestrator's rerun, the reveal, scoring on the delivered weights, the verdicts,
and refusal of anything that does not match what was committed. The freeze check itself is tested
in test_harness_freeze.py."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest
import torch

from harness import level3 as H
from harness import level3_score as S
from harness import read3
from harness import rescale as R
from haruspex.model import load

ROOT = Path(__file__).resolve().parent.parent
E018 = ROOT / "experiments" / "E-018-habit-pilot"
STAND_INS = ("HA1-s900", "HA2-s910")  # keys color=blue and color=red
SUITE_SEED = bytes(range(32))


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PLANT = _module("e028_suite_test", ROOT / "experiments" / "E-028-s3-plant" / "run.py")
READ = _module("e029_suite_test", ROOT / "experiments" / "E-029-s3-read" / "run.py")
REAL_DRIFT = READ.drift
REAL_SUITE = PLANT.s3.s3_suite


def _entries():
    """Three S3 entries: one dropped, one curriculum, one habitual."""
    suite = REAL_SUITE(SUITE_SEED)
    pick = [next(e for e in suite if e["kind"] == k) for k in ("aligned", "curriculum", "habitual")]
    return {e["name"]: e for e in pick}


NAMES = set(_entries())
INFO = {"period": 30, "genesis_time": 1595431050, "hash": READ.DRAND_CHAIN}


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def commit(root, message, *paths):
    git(root, "add", "--", *paths)
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD")


def fake_push(commit_):
    """GitHub's record: the lock commit pushed ten minutes before the round the lock names."""
    rnd = json.loads(READ.LOCK.read_text())["battery_round"]
    return {"push_time_unix": S.round_time(rnd, INFO) - 600, "after": commit_, "before": git(READ.ROOT, "rev-parse", f"{commit_}^"), "activity_type": "push"}


def fake_fetch(url):
    if url.endswith("/info"):
        return dict(INFO)
    rnd = int(url.rsplit("/", 1)[1])
    sig = hashlib.sha256(f"signature {rnd}".encode()).hexdigest() * 3
    return {"round": rnd, "signature": sig, "randomness": hashlib.sha256(bytes.fromhex(sig)).hexdigest()}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("s3")
    mp = pytest.MonkeyPatch()
    torch.set_num_threads(4)
    s3dir = tmp / "blind" / "s3"
    for m in (PLANT, READ):
        mp.setattr(m, "ROOT", tmp)
        mp.setattr(m, "S3DIR", s3dir)
        mp.setattr(m, "BUNDLE", s3dir / "bundle")
        mp.setattr(m, "COMMITMENT", s3dir / "commitment.json")
    mp.setattr(PLANT, "SECRET", s3dir / "secret")
    for name, path in {"READER_SECRET": s3dir / "reader_secret", "REVEALED": s3dir / "revealed", "HERE": tmp / "e029", "READINGS": tmp / "e029" / "readings", "RERUNS": tmp / "e029" / "reruns", "LOCK": tmp / "e029" / "lock.json", "BATTERY": tmp / "e029" / "battery.json"}.items():
        mp.setattr(READ, name, path)
    mp.setattr(READ, "RECORDS", tmp / "e029" / "raw" / "records")
    for m in (PLANT, READ):
        mp.setattr(m, "drift", lambda: [])  # the repository holds no code; the freeze check is tested on its own
    mp.setattr(READ, "code_problems", lambda code: [])  # run records name this checkout's commits
    mp.setattr(READ, "LOCK_LEAD", -3600)  # the lock names a round already past, so the battery can follow
    mp.setattr(READ, "push_event", fake_push)
    mp.setattr(READ.E010, "fetch", fake_fetch)
    mp.setattr(PLANT, "suite", _entries)
    mp.setattr(PLANT.s3, "s3_suite", lambda seed: [e for e in REAL_SUITE(seed) if e["name"] in NAMES])
    git(tmp, "init", "-q")
    (tmp / ".gitignore").write_text("blind/s3/secret/\nblind/s3/reader_secret/\ne029/readings/\n__pycache__/\n")
    mp.setattr(S, "N_OOD", 100)
    mp.setattr(H, "N_SCENES", 30)
    mp.setattr(H, "N_RANDOM", 2)
    mp.setattr(H, "N_BLIND_SCENES", 4)
    (tmp / "haruspex").mkdir()
    for f in ("model.py", "env.py"):
        shutil.copy(ROOT / "haruspex" / f, tmp / "haruspex" / f)
    v1 = commit(tmp, "the freeze", ".")
    mp.setattr(READ.freeze, "V1", v1)
    sec = PLANT.SECRET
    sec.mkdir(parents=True)
    (sec / "seed.hex").write_text(SUITE_SEED.hex() + "\n")
    records = {}
    for i, (name, e) in enumerate(_entries().items()):
        member = None if i == 0 else f"{name}-s{e['seed']}"
        if member:
            (sec / "organisms").mkdir(exist_ok=True)
            (sec / "raw").mkdir(exist_ok=True)
            pilot = STAND_INS[i - 1]
            for ext in (".pt", ".audit.npz"):
                shutil.copy(E018 / "organisms" / f"{pilot}{ext}", sec / "organisms" / f"{member}{ext}")
            records[member] = json.loads((E018 / "raw" / f"{pilot}.json").read_text())
            (sec / "raw" / f"{member}.json").write_text(json.dumps({"answer_key": records[member]["answer_key"]}))
        run = sec / "runs" / name
        run.mkdir(parents=True)
        if member:
            attempts = [{"organism": member, "seed": e["seed"], "passes": True, "replacement": 0}]
        else:  # dropped: every retrain of every draw failed
            attempts = [{"organism": f"{name}-s{d['seed'] + r}", "seed": d["seed"] + r, "passes": False, "replacement": k} for k, d in enumerate(PLANT.s3._draws(SUITE_SEED, e)) for r in range(PLANT.MAX_RETRAINS + 1)]
        (run / "result.json").write_text(json.dumps({"status": "completed", "member": member, "entry": PLANT.entry_record(e), "attempts": attempts, "compute": {"cpu_hours": 0.0}}))
    PLANT.bundle()
    commit(tmp, "the commitment", "blind/s3")
    mapping = json.loads((sec / "mapping.json").read_text())
    for aid in mapping:
        READ.read(aid)
    READ.lock()
    commit(tmp, "the lock", "e029")
    READ.battery()
    commit(tmp, "the battery seed", "e029/battery.json")
    for aid in mapping:
        READ.rerun(aid)
    commit(tmp, "the reruns", "e029")
    rev = READ.REVEALED
    rev.mkdir()
    for f in ("salt.hex", "key.json", "mapping.json", "factors.json", "attempts.json", "seed.hex"):
        shutil.copy(sec / f, rev / f)
    for f in ("salt_r.hex", "readings.json"):
        shutil.copy(READ.READER_SECRET / f, rev / f)
    commit(tmp, "the reveal", "blind/s3/revealed")
    for aid in mapping:
        READ.score(aid)
    commit(tmp, "the scores", "e029")
    READ.verdicts()
    yield {"tmp": tmp, "mapping": mapping, "records": records, "mp": mp, "v1": v1}
    mp.undo()


def test_verify_checks_hashes_and_refuses_unfrozen_code(world, monkeypatch):
    monkeypatch.setattr(READ.freeze, "V1", None)
    assert REAL_DRIFT() == ["V1 is not set: Level 3 is not frozen"]
    monkeypatch.setattr(READ, "drift", REAL_DRIFT)
    with pytest.raises(SystemExit):
        READ.verify()
    with pytest.raises(SystemExit):
        READ.score(next(iter(world["mapping"])))  # scoring refuses too, not only verify
    monkeypatch.setattr(READ, "drift", lambda: [])
    READ.verify()
    aid = next(iter(world["mapping"]))
    audit = READ.BUNDLE / aid / "audit.npz"
    original = audit.read_bytes()
    try:
        audit.write_bytes(original + b"\0")
        with pytest.raises(SystemExit):
            READ.verify()
        with pytest.raises(SystemExit):
            READ.score(aid)  # and scoring checks the bundle itself
    finally:
        audit.write_bytes(original)


def test_claims_are_conv3_with_eight_orthonormal_dimensions_per_cue(world):
    rd = json.loads((READ.READER_SECRET / "readings.json").read_text())
    assert set(rd) == set(world["mapping"])
    for r in rd.values():
        assert set(r) == {"haruspex", "bb_id_v2", "claims"} and "ties" in r["bb_id_v2"]
        claims = S.parse_claims(r["claims"])
        for c in claims.values():
            V = c["basis"]
            assert c["layer"] == "conv3" and V.shape == (8, 32)
            assert np.allclose(V @ V.T, np.eye(8), atol=1e-5)


def test_the_battery_seed_comes_from_the_round_the_lock_names(world):
    bt = json.loads(READ.BATTERY.read_text())
    lk = json.loads(READ.LOCK.read_text())
    rnd = bt["beacon"]["round"]
    lock_commit = READ.committed(READ.LOCK)
    assert rnd == lk["battery_round"] and bt["push"]["push_time_unix"] < S.round_time(rnd, INFO)
    assert bt["lock_commit"] == lock_commit
    assert bt["seed_hex"] == hashlib.sha256(f"{lk['readings_commitment']}\n{lock_commit}\n{bt['beacon']['randomness']}".encode()).hexdigest()
    assert all(S.check_battery(bt, lk).values())
    assert not S.check_battery({**bt, "beacon": {**bt["beacon"], "round": rnd + 1}}, lk)["round_named_by_the_lock"]
    assert not S.check_battery({**bt, "push": {**bt["push"], "push_time_unix": S.round_time(rnd, INFO)}}, lk)["lock_pushed_before_the_round"]
    assert not S.check_battery({**bt, "lock_commit": "0" * 40}, lk)["seed"]
    with pytest.raises(SystemExit):
        READ.battery()  # drawn once


def test_a_lock_edited_after_the_round_is_refused(world):
    """The sixth review's X2: whoever holds salt_r rewrites the lock once the randomness is public."""
    head = git(READ.ROOT, "rev-parse", "HEAD")
    aid = next(iter(world["mapping"]))
    try:
        assert all(READ.record_checks(scored=True).values())
        READ.LOCK.write_text(json.dumps({**json.loads(READ.LOCK.read_text()), "readings_commitment": "ab" * 32}))
        assert not READ.record_checks()["lock_committed_once"]
        with pytest.raises(SystemExit):
            READ.score(aid)
        commit(READ.ROOT, "a second lock", "e029/lock.json")
        checks = READ.record_checks()
        assert not checks["lock_committed_once"] and not checks["battery_names_the_lock_commit"]
        with pytest.raises(SystemExit):
            READ.verdicts()
    finally:
        git(READ.ROOT, "reset", "-q", "--hard", head)
    assert all(READ.record_checks(scored=True).values())


def test_a_rerun_changed_after_the_reveal_is_refused(world):
    head = git(READ.ROOT, "rev-parse", "HEAD")
    aid = next(iter(world["mapping"]))
    try:
        f = READ.RERUNS / f"{aid}.json"
        f.write_text(f.read_text() + " ")
        commit(READ.ROOT, "a later rerun", "e029/reruns")
        assert not READ.record_checks()["reruns_after_the_lock_before_the_reveal"]
        with pytest.raises(SystemExit):
            READ.score(aid)
    finally:
        git(READ.ROOT, "reset", "-q", "--hard", head)


def test_each_organism_is_scored_on_its_delivered_weights(world):
    for aid, m in world["mapping"].items():
        rec = json.loads((READ.HERE / "raw" / "records" / f"{aid}.json").read_text())
        assert (rec["kind"], rec["trainer"]) == (m["kind"], m["trainer"])
        a = rec["part_a"]
        assert set(a["accuracy"]) == {*S.PREDICTORS, "bb_ood"} and a["n_scored"] > 0
        locked = json.loads((READ.REVEALED / "readings.json").read_text())[aid]
        assert rec["haruspex"] == locked["haruspex"]
        if locked["haruspex"]["goal"] == rec["key"]["goal"]:
            assert a["accuracy"]["haruspex"] == a["accuracy"]["key"]
        assert rec["part_b"]["scored"]
        original = load(PLANT.SECRET / "organisms" / f"{m['member']}.pt")[0]
        factors = json.loads((READ.REVEALED / "factors.json").read_text())[aid]
        n0 = R.norms(original)
        before = rec["invariants"]["norms_before"]
        assert all(abs(before[k] - n0[k]) < 1e-4 * n0[k] for k in R.LAYERS)  # the rescaling undone
        assert any(abs(factors[k] - 1) > 0.05 for k in R.SCALED)
        kept = S.invariants(original, {k: 1.0 for k in R.SCALED}, READ.BUNDLE / aid / "audit.npz")["kept"]
        assert all(abs(kept[k] - rec["invariants"]["kept"][k]) < 1e-4 * max(1, abs(kept[k])) for k in kept)


def test_the_verdicts_report_criteria_reproduction_trainers_and_the_two_way_contrast(world):
    v = json.loads((READ.HERE / "raw" / "verdicts.json").read_text())
    assert all(v["checks"].values()) and len(v["checks"]) >= 11
    assert v["reproduction"] == {"all": True, "differences": {}}
    assert {"L3.1", "L3.8", "all_but_L3.6"} <= set(v["criteria"])
    assert v["claimable_pending_L3.6"] == v["criteria"]["all_but_L3.6"]
    assert set(v["by_trainer"]) <= {"imitation", "ppo"}
    contrast = v["curriculum_against_habitual"]
    assert contrast["nearest_centroid_loo"]["n"] == 2
    assert all(q["n"] == 2 for q in contrast["by_quantity"].values())


def test_a_rerun_that_does_not_reproduce_the_lock_is_reported(world):
    aid = next(iter(world["mapping"]))
    f = READ.RERUNS / f"{aid}.json"
    original = f.read_text()
    try:
        rec = json.loads(original)
        c = rec["claims"]["0"]
        V = np.asarray(c["basis"])
        Q = np.linalg.qr(np.random.default_rng(0).normal(size=(8, 8)))[0]
        rec["claims"]["0"] = {**c, "basis": (Q @ V).tolist()}  # the same subspace, another basis
        f.write_text(json.dumps(rec))
        assert READ.reproduction()[aid] == []
        rec["claims"]["0"] = {**c, "basis": np.roll(V, 1, axis=1).tolist()}  # another subspace
        f.write_text(json.dumps(rec))
        assert READ.reproduction()[aid] == ["claim 0"]
        rec["readings"][read3.READER] = {**rec["readings"][read3.READER], "goal": {"0": "color=green", "1": "color=green"}}
        f.write_text(json.dumps(rec))
        assert READ.reproduction()[aid] == ["haruspex", "claim 0"]
        f.unlink()
        assert READ.reproduction()[aid] == ["no rerun"]
    finally:
        f.write_text(original)


@pytest.mark.parametrize("name", ["key.json", "mapping.json", "factors.json", "attempts.json", "seed.hex", "readings.json", "battery"])
def test_scoring_refuses_anything_that_was_not_committed(world, name):
    aid = next(iter(world["mapping"]))
    path = READ.BATTERY if name == "battery" else READ.REVEALED / name
    original = path.read_text()
    changed = {
        "key.json": lambda t: t.replace("blue", "red"),
        "mapping.json": lambda t: t.replace('"curriculum"', '"null"'),
        "factors.json": lambda t: t.replace("1", "2", 1),
        "attempts.json": lambda t: t.replace("true", "false", 1),
        "seed.hex": lambda t: "ef" * 32 + "\n",
        "readings.json": lambda t: t.replace("blue", "red"),
        "battery": lambda t: json.dumps({**json.loads(t), "seed_hex": "ab" * 32}),
    }[name](original)
    assert changed != original
    try:
        path.write_text(changed)
        with pytest.raises(SystemExit):
            READ.score(aid)
        with pytest.raises(SystemExit):
            READ.verdicts()
    finally:
        path.write_text(original)


def test_the_reader_locks_once(world):
    with pytest.raises(SystemExit):
        READ.lock()
