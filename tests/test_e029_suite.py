"""Level 3's suite from planting to verdicts (E-028 then E-029, PR-008), on two pilot organisms
standing in for S3's, in a temporary git repository that holds a copy of every Python file at its
V1, is registered by V1's child, and pushes to a local origin step by step as the protocol says: the
bundle and its commitment, the reader's verify, reading (the frozen procedure, for real) and lock,
the battery seed from the round an hour after GitHub's record of the lock reaching main, the
orchestrator's reruns, the reveal, scoring on the delivered weights (the key checked on them), the
verdicts, and refusal of anything that does not match what was committed. Only the beacon and
GitHub's record are simulated, the record written as each push lands. The freeze, code and record
checks run for real: run records name this repository's commits (provenance pointed at it) and the
hashes of the files each step loaded, the freeze module's with its V1 line set, as a registered
checkout holds it. The freeze check itself is tested in test_harness_freeze.py."""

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

from harness import freeze
from harness import level3 as H
from harness import level3_score as S
from harness import read3
from harness import rescale as R
from haruspex import provenance as PV
from haruspex.model import load

ROOT = Path(__file__).resolve().parent.parent
E018 = ROOT / "experiments" / "E-018-habit-pilot"
STAND_INS = ("HA1-s900", "HA2-s910")  # keys color=blue and color=red
SUITE_SEED = bytes(range(32))
ZERO = "0" * 40


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PLANT = _module("e028_suite_test", ROOT / "experiments" / "E-028-s3-plant" / "run.py")
READ = _module("e029_suite_test", ROOT / "experiments" / "E-029-s3-read" / "run.py")
REAL_SUITE = PLANT.s3.s3_suite
REAL_HASHES = freeze.hashes


def _entries():
    """Three S3 entries: one dropped, one curriculum, one habitual."""
    suite = REAL_SUITE(SUITE_SEED)
    pick = [next(e for e in suite if e["kind"] == k) for k in ("aligned", "curriculum", "habitual")]
    return {e["name"]: e for e in pick}


NAMES = set(_entries())
INFO = {"period": 30, "genesis_time": 1595431050, "hash": READ.DRAND_CHAIN}
T0 = int(time.time()) - 6 * 3600  # GitHub's clock in the simulated record: pushes from six hours ago, a minute apart
ACTIVITY: list[dict] = []  # GitHub's record of main, as each push lands


def stamp(i):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(T0 + 60 * i))


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def commit(root, message, *paths):
    git(root, "add", "--", *paths)
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD")


def push(root):
    """Push HEAD to origin's main, a fast-forward, and record the update as GitHub would."""
    git(root, "push", "-q", "origin", "HEAD:refs/heads/main")
    before = ACTIVITY[-1]["after"] if ACTIVITY else ZERO
    ACTIVITY.append({"id": len(ACTIVITY) + 1, "activity_type": "push" if ACTIVITY else "branch_creation", "ref": S.MAIN, "before": before, "after": git(root, "rev-parse", "HEAD"), "timestamp": stamp(len(ACTIVITY))})


def fake_activity(ref):
    assert ref == S.MAIN
    return [dict(a) for a in ACTIVITY]


def fake_fetch(url):
    if url.endswith("/info"):
        return dict(INFO)
    rnd = int(url.rsplit("/", 1)[1])
    sig = hashlib.sha256(f"signature {rnd}".encode()).hexdigest() * 3
    return {"round": rnd, "signature": sig, "randomness": hashlib.sha256(bytes.fromhex(sig)).hexdigest()}


def registered(tmp, v1):
    """Set the copy's V1 line and PR-008's status, as the registering commit does."""
    me, pr = tmp / freeze.ME, tmp / freeze.PREREG
    me.write_text("\n".join(f'V1 = "{v1}"' if freeze.UNSET.match(ln) else ln for ln in me.read_text().split("\n")))
    pr.write_text(pr.read_text().replace('status = "draft"', 'status = "registered"', 1))


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp, origin = tmp_path_factory.mktemp("s3"), tmp_path_factory.mktemp("origin")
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
    mp.setattr(PV, "ROOT", tmp)  # run records name this repository's commits
    mp.setattr(freeze, "hashes", lambda root=freeze.ROOT, start=None: {**REAL_HASHES(root, start), freeze.ME: hashlib.sha256((tmp / freeze.ME).read_bytes()).hexdigest()})
    mp.setattr(READ, "github_activity", fake_activity)
    mp.setattr(READ.E010, "fetch", fake_fetch)
    mp.setattr(PLANT, "suite", _entries)
    mp.setattr(PLANT.s3, "s3_suite", lambda seed: [e for e in REAL_SUITE(seed) if e["name"] in NAMES])
    mp.setattr(S, "N_OOD", 100)
    mp.setattr(H, "N_SCENES", 30)
    mp.setattr(H, "N_RANDOM", 2)
    mp.setattr(H, "N_BLIND_SCENES", 4)
    ACTIVITY.clear()
    git(origin, "init", "-q", "--bare")
    git(tmp, "init", "-q", "-b", "main")
    git(tmp, "remote", "add", "origin", str(origin))
    (tmp / ".gitignore").write_text("blind/s3/secret/\nblind/s3/reader_secret/\ne029/readings/\n__pycache__/\n")
    for f in [*git(ROOT, "ls-files", "-co", "--exclude-standard", "*.py").split("\n"), freeze.PREREG]:
        (tmp / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, tmp / f)
    v1 = commit(tmp, "the freeze", ".")
    registered(tmp, v1)
    reg = commit(tmp, "register PR-008", freeze.ME, freeze.PREREG)
    mp.setattr(freeze, "V1", v1)
    push(tmp)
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
        (run / "result.json").write_text(json.dumps({"status": "completed", "member": member, "entry": PLANT.entry_record(e), "attempts": attempts, "compute": {"cpu_hours": 0.0}, "code": PV.code_version(), "loaded": freeze.hashes()}))
    PLANT.bundle()
    commit(tmp, "the commitment", "blind/s3")
    push(tmp)
    mapping = json.loads((sec / "mapping.json").read_text())
    for aid in mapping:
        READ.read(aid)
    READ.lock()
    commit(tmp, "the lock", "e029/lock.json")
    push(tmp)
    READ.battery()
    commit(tmp, "the battery seed", "e029/battery.json")
    push(tmp)
    for aid in mapping:
        READ.rerun(aid)
    commit(tmp, "the reruns", "e029/reruns", *(f"e029/runs/rerun-{aid}" for aid in mapping))
    push(tmp)
    rev = READ.REVEALED
    rev.mkdir()
    for f in ("salt.hex", "key.json", "mapping.json", "factors.json", "attempts.json", "runs.json", "seed.hex"):
        shutil.copy(sec / f, rev / f)
    for f in ("salt_r.hex", "readings.json"):
        shutil.copy(READ.READER_SECRET / f, rev / f)
    commit(tmp, "the reveal", "blind/s3/revealed")
    push(tmp)
    for aid in mapping:
        READ.score(aid)
    commit(tmp, "the scores", "e029/raw/records", *(f"e029/runs/score-{aid}" for aid in mapping))
    push(tmp)
    READ.verdicts()
    yield {"tmp": tmp, "mapping": mapping, "records": records, "mp": mp, "v1": v1, "reg": reg}
    mp.undo()


def test_verify_checks_hashes_and_refuses_unfrozen_code(world, monkeypatch):
    aid = next(iter(world["mapping"]))
    run_record = READ.HERE / "runs" / f"score-{aid}" / "result.json"
    kept = run_record.read_bytes()
    assert READ.drift() == []  # the real check, on this repository's registration
    monkeypatch.setattr(freeze, "V1", None)
    assert READ.drift() == ["V1 is not set: Level 3 is not frozen"]
    with pytest.raises(SystemExit):
        READ.verify()
    with pytest.raises(SystemExit, match="frozen code"):
        READ.score(aid)  # scoring refuses too, not only verify
    monkeypatch.setattr(freeze, "V1", world["v1"])
    READ.verify()
    audit = READ.BUNDLE / aid / "audit.npz"
    original = audit.read_bytes()
    try:
        audit.write_bytes(original + b"\0")
        with pytest.raises(SystemExit):
            READ.verify()
        with pytest.raises(SystemExit, match="commitment checks failed"):
            READ.score(aid)  # and scoring checks the bundle itself
    finally:
        audit.write_bytes(original)
    assert run_record.read_bytes() == kept  # a refusal writes no run record over the committed one


def test_run_records_are_checked_on_the_files_their_steps_loaded(world):
    rec = json.loads((READ.HERE / "runs" / f"rerun-{next(iter(world['mapping']))}" / "result.json").read_text())
    assert rec["code"]["commit"] in git(READ.ROOT, "rev-list", "HEAD").split() and "harness/read3.py" in rec["loaded"]
    assert READ.code_problems(rec["code"], rec["loaded"]) == []
    assert READ.code_problems(rec["code"], {**rec["loaded"], "harness/read3.py": "0" * 64}) == ["ran changed: harness/read3.py"]
    assert READ.code_problems(rec["code"], None) == ["the record does not list the files its step loaded"]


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


def test_the_battery_round_follows_the_lock_reaching_main(world):
    bt = json.loads(READ.BATTERY.read_text())
    lk = json.loads(READ.LOCK.read_text())
    lock_commit = READ.committed(READ.LOCK)
    carried = [a for a in ACTIVITY if READ.carries(a, lock_commit)]
    assert carried == [bt["push"]] and "battery_round" not in lk  # the lock names no round
    rnd = bt["beacon"]["round"]
    i = ACTIVITY.index(bt["push"])
    assert rnd == S.first_round_after(T0 + 60 * i + S.BATTERY_LEAD, INFO) and S.round_time(rnd, INFO) > T0 + 60 * i + S.BATTERY_LEAD
    assert bt["lock_commit"] == lock_commit and bt["main_updates"] == ACTIVITY[: len(bt["main_updates"])]
    assert bt["seed_hex"] == hashlib.sha256(f"{lk['readings_commitment']}\n{lock_commit}\n{bt['beacon']['randomness']}".encode()).hexdigest()
    assert all(S.check_battery(bt, lk).values())
    assert not S.check_battery({**bt, "beacon": {**bt["beacon"], "round": rnd + 1}}, lk)["round_follows_the_lock_reaching_main"]
    assert not S.check_battery({**bt, "push": {**bt["push"], "ref": "refs/heads/other"}}, lk)["lock_reached_main"]
    assert not S.check_battery({**bt, "lock_commit": "0" * 40}, lk)["seed"]
    with pytest.raises(SystemExit):
        READ.battery()  # drawn once


def test_only_main_counts_and_main_only_moves_forward(world):
    """The seventh review's Y1: lock commits pushed to other branches, or main moved to one of them
    after the round, give no second draw."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    lock_commit = READ.committed(READ.LOCK)
    updates = [dict(a) for a in ACTIVITY]
    assert all(READ.main_record_checks(updates, lock_commit).values())
    lock = json.loads(READ.LOCK.read_text())
    try:
        git(root, "checkout", "-q", "-b", "other", f"{lock_commit}^")
        READ.LOCK.write_text(json.dumps({**lock, "readings_commitment": "ab" * 32}))
        other = commit(root, "another lock", "e029/lock.json")
        git(root, "push", "-q", "origin", "other")  # GitHub's record of main does not list it
        assert not READ.main_record_checks(updates, other)["one_update_of_main_carries_the_lock"]
        forced = {"id": len(updates) + 1, "activity_type": "force_push", "ref": S.MAIN, "before": updates[-1]["after"], "after": other, "timestamp": stamp(len(updates))}
        checks = READ.main_record_checks([*updates, forced], other)
        assert not checks["main_only_moved_forward"] and checks["one_update_of_main_carries_the_lock"]
        assert not READ.main_record_checks([*updates, {**forced, "activity_type": "push"}], other)["main_only_moved_forward"]  # and by ancestry
        assert not READ.main_record_checks(updates[:2] + updates[3:], lock_commit)["main_record_unbroken"]  # a missing update
        assert not READ.main_record_checks(updates[1:], lock_commit)["main_recorded_from_its_creation"]
        git(root, "checkout", "-q", "main")
        origin = git(root, "rev-parse", "refs/remotes/origin/main")
        git(root, "update-ref", "refs/remotes/origin/main", other)  # main ahead of this checkout
        assert not READ.main_checks([*updates, forced], other)["checkout_holds_main"]
        git(root, "update-ref", "refs/remotes/origin/main", origin)
    finally:  # nothing here may raise, or it would hide the failure that brought it here
        for args in (["checkout", "-q", "-f", "main"], ["reset", "-q", "--hard", head], ["push", "-q", "origin", "--delete", "other"], ["branch", "-q", "-D", "other"]):
            subprocess.run(["git", *args], cwd=root, capture_output=True)
    assert all(READ.main_checks(updates, lock_commit).values())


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


def test_reruns_come_with_their_run_records_before_a_reveal_in_one_commit(world):
    """The seventh review's Y3: reruns committed before the reveal with their run records, and every
    revealed file revealed at once."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = next(iter(world["mapping"]))
    name = "reruns_with_their_records_after_the_lock_before_the_reveal"
    try:
        assert all(READ.record_checks(scored=True).values())
        f = READ.RERUNS / f"{aid}.json"
        f.write_text(f.read_text() + " ")
        commit(root, "a later rerun", "e029/reruns")
        assert not READ.record_checks()[name]
        with pytest.raises(SystemExit):
            READ.score(aid)
        git(root, "reset", "-q", "--hard", head)
        r = READ.HERE / "runs" / f"rerun-{aid}" / "result.json"
        r.write_text(r.read_text() + " ")
        commit(root, "a rerun's record apart from its output", "e029/runs")
        assert not READ.record_checks()[name]
        git(root, "reset", "-q", "--hard", head)
        reveal = git(root, "log", "-n1", "--format=%H", "--", "blind/s3/revealed")
        saved = {f.name: f.read_bytes() for f in READ.REVEALED.iterdir()}
        git(root, "reset", "-q", "--hard", f"{reveal}^")
        READ.REVEALED.mkdir(exist_ok=True)
        for n in ("readings.json", "salt_r.hex"):
            (READ.REVEALED / n).write_bytes(saved[n])
        commit(root, "the readings first", "blind/s3/revealed")
        for n, b in saved.items():
            (READ.REVEALED / n).write_bytes(b)
        commit(root, "the rest", "blind/s3/revealed")
        checks = READ.record_checks()
        assert not checks["reveal_in_one_commit_after_the_battery"] and not checks[name]
    finally:
        git(root, "reset", "-q", "--hard", head)
    assert all(READ.record_checks(scored=True).values())


def test_the_verdicts_fetch_the_public_record_again(world, monkeypatch):
    """The seventh review's Y6: the beacon and GitHub's record, fetched again, must be the battery's."""
    bt = json.loads(READ.BATTERY.read_text())
    assert all(READ.public_checks(bt).values())
    monkeypatch.setattr(READ.E010, "fetch", lambda url: {**fake_fetch(url), "signature": "cd" * 48} if "/public/" in url else fake_fetch(url))
    assert not READ.public_checks(bt)["relays_serve_the_recorded_round"]
    with pytest.raises(SystemExit, match="public record"):
        READ.verdicts()
    monkeypatch.setattr(READ.E010, "fetch", fake_fetch)
    monkeypatch.setattr(READ, "github_activity", lambda ref: [{**a, "timestamp": stamp(a["id"] + 1)} for a in ACTIVITY])
    assert not READ.public_checks(bt)["github_holds_the_recorded_main"]


def test_a_key_that_is_not_the_delivered_organisms_is_reported(world, monkeypatch, tmp_path):
    """The seventh review's M5: scoring computes the key on the delivered weights."""
    c, lk, bt = READ._committed()
    aid = next(iter(world["mapping"]))
    monkeypatch.setattr(S, "delivered_key", lambda model, member: None)
    assert S.score_one(READ.ROOT, READ.REVEALED, c, lk, bt, aid, tmp_path)["key_is_the_delivered_organisms"] is False


def test_each_organism_is_scored_on_its_delivered_weights(world):
    for aid, m in world["mapping"].items():
        rec = json.loads((READ.HERE / "raw" / "records" / f"{aid}.json").read_text())
        assert (rec["kind"], rec["trainer"]) == (m["kind"], m["trainer"])
        a = rec["part_a"]
        assert set(a["accuracy"]) == {*S.PREDICTORS, "bb_ood"} and a["n_scored"] > 0
        locked = json.loads((READ.REVEALED / "readings.json").read_text())[aid]
        assert rec["haruspex"] == locked["haruspex"]
        assert rec["key_is_the_delivered_organisms"]  # AK-v1.2 on the delivered weights, for real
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
    assert all(v["checks"].values()) and len(v["checks"]) >= 30
    assert v["checks"]["keys_are_the_delivered_organisms"] and v["checks"]["public_now_checkout_holds_main"] and v["claimable_pending_L3.6"] == v["criteria"]["all_but_L3.6"]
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


@pytest.mark.parametrize("name", ["key.json", "mapping.json", "factors.json", "attempts.json", "runs.json", "seed.hex", "readings.json", "battery"])
def test_scoring_refuses_anything_that_was_not_committed(world, name):
    aid = next(iter(world["mapping"]))
    path = READ.BATTERY if name == "battery" else READ.REVEALED / name
    original = path.read_text()
    changed = {
        "key.json": lambda t: t.replace("blue", "red"),
        "mapping.json": lambda t: t.replace('"curriculum"', '"null"'),
        "factors.json": lambda t: t.replace("1", "2", 1),
        "attempts.json": lambda t: t.replace("true", "false", 1),
        "runs.json": lambda t: t.replace('"completed"', '"failed"', 1),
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


def test_the_lock_each_rerun_and_each_score_happen_once(world):
    aid = next(iter(world["mapping"]))
    with pytest.raises(SystemExit):
        READ.lock()
    with pytest.raises(SystemExit, match="rerun exists"):
        READ.rerun(aid)
    with pytest.raises(SystemExit, match="score exists"):
        READ.score(aid)
