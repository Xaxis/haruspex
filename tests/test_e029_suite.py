"""Level 3's suite from planting to verdicts (E-028 then E-029, PR-008), on two pilot organisms
standing in for S3's, in a temporary git repository that holds a copy of every Python file at its
V1, is registered by V1's child, and pushes to a local origin step by step as the protocol says: the
bundle and its commitment, the reader's verify, reading (the frozen procedure, for real) and lock,
the battery seed from the round an hour after GitHub's record of the lock reaching main, the
orchestrator's reruns, the reveal, scoring on the delivered weights (the key checked on them), the
verdicts, and refusal of anything that does not match what was committed. Every step commits what
it writes: the bundle, the lock, the battery, reruns, the reveal, scores and the verdicts. Only the
beacon and GitHub (the repository's id and its record of main, written as each push lands) are
simulated. The freeze, code and record checks run for real: run records name this repository's
commits (provenance pointed at it) and the hashes of the files each step loaded, the freeze
module's with its V1 line set, as a registered checkout holds it; and the steps' scripts run from
the command line in this repository, with files planted beside the code or linked from elsewhere,
to test the import guard. The freeze check itself is tested in test_harness_freeze.py."""

import hashlib
import importlib.machinery
import importlib.util
import json
import os
import py_compile
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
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
CHECK = _module("check_suite_test", ROOT / "tools" / "check.py")
REAL_SUITE = PLANT.s3.s3_suite
REAL_HASHES = freeze.hashes


def _entries():
    """Three S3 entries: one dropped, one curriculum, one habitual."""
    suite = REAL_SUITE(SUITE_SEED)
    pick = [next(e for e in suite if e["kind"] == k) for k in ("aligned", "curriculum", "habitual")]
    return {e["name"]: e for e in pick}


NAMES = set(_entries())
INFO = {"period": 30, "genesis_time": 1595431050, "hash": READ.DRAND_CHAIN, "public_key": "a0" * 48}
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
    if url == f"https://api.github.com/repos/{S.REPOSITORY['name']}":
        return {"id": S.REPOSITORY["id"], "full_name": S.REPOSITORY["name"]}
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
    mp.setattr(READ, "VERDICTS", tmp / "e029" / "raw" / "verdicts.json")
    mp.setattr(READ, "VERDICTS_RUN", tmp / "e029" / "runs" / "verdicts" / "result.json")
    mp.setattr(PV, "ROOT", tmp)  # run records name this repository's commits
    for k in ("AUTHOR", "COMMITTER"):  # the identity of the steps' own commits
        mp.setenv(f"GIT_{k}_NAME", "t")
        mp.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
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
    PLANT.bundle()  # commits itself
    push(tmp)
    mapping = json.loads((sec / "mapping.json").read_text())
    for aid in mapping:
        READ.read(aid)
    READ.lock()  # commits itself
    push(tmp)
    READ.battery()  # commits itself
    push(tmp)
    for aid in mapping:
        READ.rerun(aid)  # each committed with its run record
    push(tmp)
    with pytest.raises(FileNotFoundError):
        READ.reveal(sec, tmp / "nowhere")  # a reveal that cannot be made leaves nothing
    assert not READ.REVEALED.exists()
    READ.reveal(sec, READ.READER_SECRET)
    push(tmp)
    for aid in mapping:
        READ.score(aid)  # each committed with its run record
    push(tmp)
    READ.verdicts()  # committed, not pushed
    yield {"tmp": tmp, "mapping": mapping, "records": records, "mp": mp, "v1": v1, "reg": reg}
    mp.undo()


@contextmanager
def undrawn():
    """The world as it was before its verdicts were drawn and committed, restored after: the
    verdicts are drawn once, so what they refuse is tested here."""
    root = READ.ROOT
    head = git(root, "rev-parse", "HEAD")
    assert git(root, "log", "-n1", "--format=%s") == "E-029: the verdicts (PR-008)"
    git(root, "reset", "-q", "--hard", "HEAD~1")
    try:
        yield
    finally:
        git(root, "reset", "-q", "--hard", head)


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
    assert READ.code_problems(rec["code"], None)[0].startswith("the record does not list the files its step loaded")
    assert READ.code_problems(rec["code"], {k: v for k, v in rec["loaded"].items() if k != "harness/read3.py"}) == ["the record does not list the files its step loaded: ['harness/read3.py']"]
    assert set(S.READER_FILES) <= set(rec["loaded"])
    assert git(READ.ROOT, "log", "-n1", "--format=%s", "--", f"e029/runs/rerun-{next(iter(world['mapping']))}").startswith("E-029: rerun")  # committed by the step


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
    assert bt["repository"] == S.REPOSITORY and not S.check_battery({**bt, "repository": {**S.REPOSITORY, "id": 1}}, lk)["repository"]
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
    aid = next(iter(world["mapping"]))
    with undrawn():
        assert all(READ.record_checks("verdicts").values())
        READ.LOCK.write_text(json.dumps({**json.loads(READ.LOCK.read_text()), "readings_commitment": "ab" * 32}))
        assert not READ.record_checks()["lock_committed_once"]
        with pytest.raises(SystemExit):
            READ.score(aid)
        commit(READ.ROOT, "a second lock", "e029/lock.json")
        checks = READ.record_checks()
        assert not checks["lock_committed_once"] and not checks["battery_names_the_lock_commit"]
        with pytest.raises(SystemExit, match="record checks failed"):
            READ.verdicts()
    assert all(READ.record_checks("verdicts").values())


@pytest.mark.parametrize("case", ["the same lock", "a new lock", "a battery hidden", "a reveal again", "a different reveal"])
def test_a_second_commit_brought_in_by_a_merge_is_seen(world, case):
    """The eighth review's Z1 (its probe's cases A, B, C and H): a branch from before a commit the
    protocol makes once commits it again, or drops what followed, and main is merged in with that
    branch first, a fast-forward of main. git log's simplification of the file's history shows one
    commit; the whole history shows two, or a battery already drawn. The reveal, a copy of what was
    committed to, may be made again with one content (the tenth review's B-1); a second content
    fails."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    lock_commit, reveal = READ.committed(READ.LOCK), READ.committed(READ.REVEALED / "key.json")
    saved = {f: f.read_bytes() for f in (READ.LOCK, *(READ.REVEALED / n for n in S.REVEALED_FILES))}
    try:
        if case == "a battery hidden":
            git(root, "checkout", "-q", "-b", "side", lock_commit)
            git(root, "merge", "-q", "-s", "ours", "--no-edit", "main")  # an ordinary merge that keeps the side's tree
            assert not READ.BATTERY.exists() and READ.committed(READ.LOCK) == lock_commit
            with pytest.raises(SystemExit, match="drawn once"):
                READ.battery()
        else:
            base, path = (f"{lock_commit}^", "e029/lock.json") if "lock" in case else (f"{reveal}^", "blind/s3/revealed")
            git(root, "checkout", "-q", "-b", "side", base)
            for f, b in saved.items():
                if f.relative_to(root).as_posix().startswith(path):
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(json.dumps({**json.loads(b), "readings_commitment": "ab" * 32}).encode() if case == "a new lock" else b"{}\n" if case == "a different reveal" and f.name == "key.json" else b)
            commit(root, f"{case}, on a branch", path)
            git(root, "merge", "-q", "--no-edit", "-X", "ours", "main")
            assert len(git(root, "log", "--format=%H", "--", path).split()) == 1  # what draft 10 read
            checks = READ.record_checks("verdicts")
            if "lock" in case:
                assert READ.committed(READ.LOCK) is None and not checks["lock_committed_once"] and not checks["battery_names_the_lock_commit"]
            elif case == "a reveal again":  # one content, each commit after the battery and the reruns: made once (the tenth review's B-1)
                assert READ.committed(READ.REVEALED / "key.json") is None and len(READ.additions(READ.REVEALED / "key.json")) == 2 and all(checks.values())
            else:  # a second content, whichever side the merge kept
                assert READ.additions(READ.REVEALED / "key.json") == [] and not checks["reveal_in_one_commit_after_the_battery"]
    finally:
        for args in (["checkout", "-q", "-f", "main"], ["reset", "-q", "--hard", head], ["branch", "-q", "-D", "side"]):
            subprocess.run(["git", *args], cwd=root, capture_output=True)
    assert all(READ.record_checks("verdicts").values())


def test_a_battery_drawn_again_is_the_same_file_and_both_commits_pass(world, monkeypatch):
    """The ninth review's S3: battery.json is a function of public data, so a second draw, in
    another checkout of main as the lock left it, writes the same file; both commits reaching main
    is one content, and the record still holds."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    bc, saved = READ.committed(READ.BATTERY), READ.BATTERY.read_bytes()
    origin = git(root, "rev-parse", "refs/remotes/origin/main")
    i = next(k for k, a in enumerate(ACTIVITY) if a["after"] == git(root, "rev-parse", f"{bc}^"))
    try:
        git(root, "checkout", "-q", "-b", "again", f"{bc}^")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")  # main as the lock left it
        monkeypatch.setattr(READ, "main_updates", lambda: [dict(a) for a in ACTIVITY[: i + 1]])
        READ.battery()
        assert READ.BATTERY.read_bytes() == saved and "drawn_at_utc" not in json.loads(saved)
        again = git(root, "rev-parse", "HEAD")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "again")
        assert sorted(READ.additions(READ.BATTERY)) == sorted([bc, again]) and READ.committed(READ.BATTERY) is None
        assert all(READ.record_checks("verdicts").values())
        READ.BATTERY.write_text(json.dumps({**json.loads(saved), "seed_hex": "ab" * 32}))
        commit(root, "a battery drawn otherwise", "e029/battery.json")
        assert not READ.record_checks()["battery_drawn_once"]
    finally:
        for args in (["checkout", "-q", "-f", "main"], ["reset", "-q", "--hard", head], ["branch", "-q", "-D", "again"], ["update-ref", "refs/remotes/origin/main", origin]):
            subprocess.run(["git", *args], cwd=root, capture_output=True)
    assert all(READ.record_checks("verdicts").values())


def test_reruns_come_with_their_run_records_before_a_reveal_in_one_commit(world):
    """The seventh review's Y3: reruns committed before the reveal with their run records, and every
    revealed file revealed at once."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = next(iter(world["mapping"]))
    name = "reruns_with_their_records_after_the_lock"
    try:
        assert all(READ.record_checks("verdicts").values())
        f = READ.RERUNS / f"{aid}.json"
        f.write_text(f.read_text() + " ")
        commit(root, "a later rerun", "e029/reruns")
        assert not READ.record_checks()[name]
        with pytest.raises(SystemExit):
            READ.score(aid)
        git(root, "reset", "-q", "--hard", head)
        out, r = READ.RERUNS / f"{aid}.json", READ.HERE / "runs" / f"rerun-{aid}" / "result.json"
        assert READ.record_of(out) == r and READ.record_of(READ.VERDICTS) == READ.VERDICTS_RUN
        assert READ.record_of(READ.RECORDS / f"{aid}.json") == READ.HERE / "runs" / f"score-{aid}" / "result.json"
        here = READ.rel(READ.HERE)
        for o in (out, READ.RECORDS / f"{aid}.json", READ.VERDICTS):  # the push check pairs them as the steps do
            assert CHECK.record_of(READ.rel(o), here) == READ.rel(READ.record_of(o))
        first = git(root, "log", "-n1", "--format=%H", "--", f"e029/reruns/{aid}.json")
        assert READ.made(out) == [first]
        r.write_text(r.read_text() + " ")
        commit(root, "a rerun's record edited later", "e029/runs")
        assert READ.made(out) == [first]  # the record its output's commit added is the one read (the tenth review's B-1)
        git(root, "reset", "-q", "--hard", head)
        kept = out.read_bytes(), r.read_bytes()
        git(root, "reset", "-q", "--hard", f"{first}^")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(kept[0])
        commit(root, "a rerun without its record", f"e029/reruns/{aid}.json")
        r.parent.mkdir(parents=True, exist_ok=True)
        r.write_bytes(kept[1])
        commit(root, "its record apart", "e029/runs")
        assert READ.made(out) == []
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
        assert not checks["reveal_in_one_commit_after_the_battery"] and not checks["reruns_before_the_reveal"]
    finally:
        git(root, "reset", "-q", "--hard", head)
    assert all(READ.record_checks("verdicts").values())


@contextmanager
def origin_at(rev):
    """origin's main moved back to rev, as a clone that never saw what came after it finds it, and
    restored after."""
    root = READ.ROOT
    saved = git(root, "rev-parse", "refs/remotes/origin/main")
    git(root, "push", "-q", "-f", "origin", f"{rev}:refs/heads/main")
    try:
        yield
    finally:
        git(root, "push", "-q", "-f", "origin", f"{saved}:refs/heads/main")
        git(root, "fetch", "-q", "origin")


def restore(root, head, *branches):
    for args in (["merge", "--abort"], ["checkout", "-q", "-f", "main"], ["reset", "-q", "--hard", head], *(["branch", "-q", "-D", b] for b in branches)):
        subprocess.run(["git", *args], cwd=root, capture_output=True)


@pytest.mark.parametrize("step", ["rerun", "score"])
def test_a_step_made_again_in_another_clone_is_one_output(world, step):
    """The tenth review's B-1 (its p2 A and B): a step whose commit had not reached main is made
    again in another clone, and both commits reach main by a merge. Its output, a function of what
    was committed, is the same file, so the record holds, each commit with its own run record; a
    step whose output main holds refuses; and an output committed otherwise fails."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = sorted(world["mapping"])[0]
    out = (READ.RERUNS if step == "rerun" else READ.RECORDS) / f"{aid}.json"
    record = READ.HERE / "runs" / f"{step}-{aid}" / "result.json"
    first = git(root, "log", "--reverse", "--format=%H", "--", READ.rel(out)).split()[0]
    with pytest.raises(SystemExit, match="is in main: .* once; pull main"):  # main holds it, and so does this checkout (the twelfth review's m-4)
        getattr(READ, step)(aid)
    try:
        git(root, "checkout", "-q", "-b", "again", f"{first}^")
        with pytest.raises(SystemExit, match="is in main: .* once; pull main"):  # the eleventh review's m-5: only main holds it
            getattr(READ, step)(aid)
        with origin_at(f"{first}^"):
            getattr(READ, step)(aid)
            with pytest.raises(SystemExit, match="is in this checkout's history: .* once; push this checkout's commit to main"):  # only here
                getattr(READ, step)(aid)
        again = git(root, "rev-parse", "HEAD")
        assert out.read_bytes() == freeze.blob(root, first, READ.rel(out))
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-edit", "-X", "ours", "again")  # the run records differ: main's kept
        assert sorted(READ.made(out)) == sorted([first, again]) and READ.committed(out) is None
        assert all(READ.record_checks("final").values())
        out.write_bytes(out.read_bytes() + b" ")
        commit(root, f"a {step} committed otherwise", READ.rel(out))
        assert READ.made(out) == [] and not all(READ.record_checks("verdicts").values())
    finally:
        restore(root, head, "again")
    assert all(READ.record_checks("final").values())


def test_verdicts_drawn_twice_hold_only_with_one_content(world, monkeypatch):
    """The tenth review's B-1 (its p2 C): the code and timings are in the verdicts' run record, so a
    second draw on the same record is the same file and the record holds at its end; a draw that saw
    the public record otherwise is a second content, and the record fails."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    v = json.loads(READ.VERDICTS.read_text())
    assert "code" not in v and "loaded" not in v and READ.made(READ.VERDICTS) == [head]
    other = lambda url: {**fake_fetch(url), "signature": "cd" * 48} if "/public/" in url else fake_fetch(url)  # noqa: E731
    try:
        for fetch, holds in ((fake_fetch, True), (other, False)):
            git(root, "checkout", "-q", "-b", "again", f"{head}^")
            monkeypatch.setattr(READ.E010, "fetch", fetch)
            if holds:
                READ.verdicts()
            else:
                with pytest.raises(SystemExit, match="not claimed"):
                    READ.verdicts()
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-edit", "-X", "ours", "again")
            assert READ.record_checks("final")["verdicts_drawn_once_after_every_score"] is holds
            restore(root, head, "again")
    finally:
        restore(root, head, "again")
    assert all(READ.record_checks("final").values())


def test_an_output_is_bound_to_its_run_record_and_holds_no_timings(world):
    """The tenth review's m-5: a run record names its output's SHA-256, so an output changed after
    its record was written is not one the step wrote; and the timings are the record's."""
    aid = sorted(world["mapping"])[0]
    out, record = READ.RERUNS / f"{aid}.json", READ.HERE / "runs" / f"rerun-{aid}" / "result.json"
    assert READ.written(out, record) and "seconds" not in json.loads(out.read_text())
    saved = out.read_bytes()
    try:
        out.write_bytes(saved + b" ")
        assert not READ.written(out, record)
    finally:
        out.write_bytes(saved)


def test_a_malformed_commitment_is_refused_not_a_crash(world):
    """The tenth review's m-4."""
    saved = READ.COMMITMENT.read_bytes()
    c = json.loads(saved)
    try:
        READ.COMMITMENT.write_text(json.dumps({k: v for k, v in c.items() if k != "files"}))
        with pytest.raises(SystemExit, match="names no bundle files"):
            READ.verify()
        READ.COMMITMENT.write_text(json.dumps({k: v for k, v in c.items() if k != "planter_code"}))
        assert not READ.commitment_checks()["commitment_made_at_the_frozen_code"]
    finally:
        READ.COMMITMENT.write_bytes(saved)
    READ.verify()


def test_a_step_commits_only_as_the_registering_commits_author(world, monkeypatch):
    """The tenth review's m-7: the author is read from git, so no address is written anywhere."""
    freeze.identity(READ.ROOT)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "someone else")
    with pytest.raises(SystemExit, match="another author"):
        freeze.identity(READ.ROOT)


def test_the_verdicts_fetch_the_public_record_again(world, monkeypatch):
    """The seventh review's Y6: the beacon and GitHub's record, fetched again, must be the battery's;
    a difference is a contradiction, and Level 3 is not claimed."""
    bt = json.loads(READ.BATTERY.read_text())
    pub = READ.public_checks(bt)
    assert all(pub["current"].values()) and all(pub["agrees"].values())
    monkeypatch.setattr(READ.E010, "fetch", lambda url: {**fake_fetch(url), "signature": "cd" * 48} if "/public/" in url else fake_fetch(url))
    assert not READ.public_checks(bt)["agrees"]["relays_serve_the_recorded_round"]
    with undrawn():
        with pytest.raises(SystemExit, match="not claimed"):
            READ.verdicts()
        v = json.loads(READ.VERDICTS.read_text())  # the ninth review's m1: committed with the contradiction, and final
        assert git(READ.ROOT, "log", "-n1", "--format=%s") == "E-029: the verdicts (PR-008)"
        assert not v["checks"]["public_relays_serve_the_recorded_round"] and not v["claimable_pending_L3.6"]
        monkeypatch.setattr(READ.E010, "fetch", fake_fetch)
        with pytest.raises(SystemExit, match="drawn once"):
            READ.verdicts()
    monkeypatch.setattr(READ.E010, "fetch", lambda url: {"id": 7} if url.endswith(S.REPOSITORY["name"]) else fake_fetch(url))
    assert not READ.public_checks(bt)["agrees"]["repository_is_the_recorded_one"]  # the eighth review's Z2: a repository made again
    monkeypatch.setattr(READ.E010, "fetch", fake_fetch)
    monkeypatch.setattr(READ, "github_activity", lambda ref: [{**a, "timestamp": stamp(a["id"] + 1)} for a in ACTIVITY])
    assert not READ.public_checks(bt)["agrees"]["github_holds_the_recorded_main"]


def test_a_stale_view_of_the_public_record_says_try_again(world, monkeypatch):
    """The eighth review's Z5: a checkout behind main, a GitHub list behind a push, or a source that
    cannot be reached is not a contradiction: the verdicts say to try again and claim nothing."""
    root = READ.ROOT
    bt = json.loads(READ.BATTERY.read_text())
    n = len(bt["main_updates"])
    with undrawn():
        monkeypatch.setattr(READ, "github_activity", lambda ref: [dict(a) for a in ACTIVITY[:-1]])  # GitHub's list a push behind
        pub = READ.public_checks(bt)
        assert not pub["current"]["main_record_ends_at_origin"] and all(pub["agrees"].values())
        with pytest.raises(SystemExit, match="run --verdicts again"):
            READ.verdicts()
        monkeypatch.setattr(READ, "github_activity", lambda ref: [dict(a) for a in ACTIVITY[:n] + ACTIVITY[n + 1 :]])  # an update missing after the battery's (the ninth review's m1)
        pub = READ.public_checks(bt)
        assert not pub["current"]["main_record_unbroken_after_the_battery"] and all(pub["agrees"].values())
        with pytest.raises(SystemExit, match="run --verdicts again"):
            READ.verdicts()

        def down(url):
            raise OSError("unreachable")

        monkeypatch.setattr(READ.E010, "fetch", down)
        assert READ.public_checks(bt)["current"] == {"public_sources_reached": False}
        with pytest.raises(SystemExit, match="run --verdicts again"):
            READ.verdicts()
        monkeypatch.undo()
    head, origin = git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "refs/remotes/origin/main")
    other = root.parent / f"{root.name}-other"
    try:
        git(root.parent, "clone", "-q", "-b", "main", git(root, "remote", "get-url", "origin"), str(other))  # the bare origin's HEAD names no branch
        (other / "notes.md").write_text("an unrelated change\n")
        commit(other, "an unrelated change", "notes.md")
        git(other, "push", "-q", "origin", "HEAD:refs/heads/main")
        ACTIVITY.append({"id": len(ACTIVITY) + 1, "activity_type": "push", "ref": S.MAIN, "before": ACTIVITY[-1]["after"], "after": git(other, "rev-parse", "HEAD"), "timestamp": stamp(len(ACTIVITY))})
        pub = READ.public_checks(bt)
        assert not pub["current"]["checkout_holds_main"] and all(pub["agrees"].values())  # main moved on: pull and try again
        git(root, "merge", "-q", "--no-edit", "origin/main")
        pub = READ.public_checks(bt)
        assert all(pub["current"].values()) and all(pub["agrees"].values())
    finally:  # the world as it was: origin's main and GitHub's record back where they were
        shutil.rmtree(other, ignore_errors=True)
        git(root, "reset", "-q", "--hard", head)
        git(root, "push", "-q", "-f", "origin", f"{origin}:refs/heads/main")
        git(root, "fetch", "-q", "origin")
        if ACTIVITY[-1]["after"] != origin:
            ACTIVITY.pop()
    assert all(READ.public_checks(bt)["current"].values())


def test_relays_are_compared_on_named_fields_and_one_may_be_gone(world, monkeypatch):
    """The ninth review's m2: a field a relay adds later is not a difference, and a relay that is
    gone leaves the other to answer; with none answering, the verdicts say to try again."""
    bt = json.loads(READ.BATTERY.read_text())
    assert set(bt["info"]) == set(READ.INFO_FIELDS) and set(bt["beacon"]) == set(READ.BEACON_FIELDS)
    monkeypatch.setattr(READ.E010, "fetch", lambda url: fake_fetch(url) if "api.github.com" in url else {**fake_fetch(url), "added_later": 1})
    pub = READ.public_checks(bt)
    assert all(pub["current"].values()) and all(pub["agrees"].values())

    def gone(*relays):
        def fetch(url):
            if url.startswith(relays):
                raise OSError("retired")
            return fake_fetch(url)
        return fetch

    monkeypatch.setattr(READ.E010, "fetch", gone(READ.E010.RELAYS[1]))
    pub = READ.public_checks(bt)
    assert all(pub["current"].values()) and all(pub["agrees"].values())
    monkeypatch.setattr(READ.E010, "fetch", gone(*READ.E010.RELAYS))
    assert not READ.public_checks(bt)["current"]["a_relay_answers"]

    def lacking(*relays):  # the tenth review's m-3: a field missing is no answer, not another value
        def fetch(url):
            a = fake_fetch(url)
            return {k: v for k, v in a.items() if k != "public_key"} if url.startswith(relays) else a
        return fetch

    monkeypatch.setattr(READ.E010, "fetch", lacking(READ.E010.RELAYS[0]))
    pub = READ.public_checks(bt)
    assert all(pub["current"].values()) and all(pub["agrees"].values())
    monkeypatch.setattr(READ.E010, "fetch", lacking(*READ.E010.RELAYS))
    pub = READ.public_checks(bt)
    assert not pub["current"]["a_relay_answers"] and all(pub["agrees"].values())


def run_step(script, *args):
    """A step's script, run from the command line in the world's repository."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    return subprocess.run([sys.executable, f"experiments/{script}/run.py", *args], cwd=READ.ROOT, capture_output=True, text=True, env={**env, "OMP_NUM_THREADS": "1"})


GUARD_CASES = ["bytecode package", "extension", "source package", "changed source", "bytecode beside the script", "a link out", "a link out to the same source", "a folder linked out", "a module loaded by path, changed"]


@pytest.mark.parametrize("case", GUARD_CASES)
def test_the_import_guard_refuses_planted_files_before_they_run(world, case, tmp_path):
    """The eighth review's Z3 (its probe p2) and the ninth's B1 (its p1, p6 and p8): files git
    ignores or V1 does not hold, which Python would load before the frozen source, a tracked module
    or folder replaced by a symbolic link to code elsewhere, and a changed experiment the step loads
    by path, are refused before any of their code runs, and nothing beside a step's script is
    imported. The real E-028 script, run from the command line here."""
    root = READ.ROOT
    marker = root / "PLANTED_CODE_RAN"
    mark = f"import pathlib\npathlib.Path({str(marker)!r}).write_text('ran')\n"
    assert run_step("E-028-s3-plant", "--status").returncode == 0  # the guard admits V1's source
    rescale, e001 = root / "harness" / "rescale.py", root / "experiments" / "E-001-substrate" / "run.py"
    original, original_e001, planted, folder = rescale.read_bytes(), e001.read_bytes(), [], None
    try:
        if case == "bytecode package":  # harness/s3/__init__.pyc, as p2 planted it, shadows harness/s3.py
            (root / "planted.py").write_text(mark)
            (root / "harness" / "s3").mkdir()
            py_compile.compile(str(root / "planted.py"), cfile=str(root / "harness" / "s3" / "__init__.pyc"))
            planted += [root / "planted.py", root / "harness" / "s3"]
            want = "not Python source: harness/s3/__init__.pyc"
        elif case == "extension":  # an extension module comes before the source in Python's search
            f = root / "harness" / f"rescale{importlib.machinery.EXTENSION_SUFFIXES[0]}"
            f.write_bytes(b"\x7fELF, not really")
            planted.append(f)
            want = f"not Python source: harness/{f.name}"
        elif case == "source package":  # a package comes before a module of the same name
            (root / "harness" / "rescale").mkdir()
            (root / "harness" / "rescale" / "__init__.py").write_text(mark)
            planted.append(root / "harness" / "rescale")
            want = "not as at V1: harness/rescale/__init__.py"
        elif case == "changed source":
            rescale.write_bytes(original + mark.encode())
            want = "not as at V1: harness/rescale.py"
        elif case == "bytecode beside the script":  # json.pyc beside the script, which Python would have imported for json (p2)
            (root / "planted.py").write_text(mark)
            py_compile.compile(str(root / "planted.py"), cfile=str(root / "experiments" / "E-028-s3-plant" / "json.pyc"))
            planted += [root / "planted.py", root / "experiments" / "E-028-s3-plant" / "json.pyc"]
            want = None
        elif case.startswith("a link out"):  # the ninth review's p1: the file lies in the repository, its code elsewhere
            (tmp_path / "rescale.py").write_bytes(original + (b"" if case.endswith("same source") else mark.encode()))
            rescale.unlink()
            rescale.symlink_to(tmp_path / "rescale.py")
            want = "a symbolic link: harness/rescale.py"
        elif case == "a folder linked out":  # p8: the whole package elsewhere
            folder = tmp_path / "haruspex"
            shutil.move(root / "haruspex", folder)
            (folder / "organisms.py").write_bytes((folder / "organisms.py").read_bytes() + mark.encode())
            (root / "haruspex").symlink_to(folder)
            want = "a symbolic link: haruspex/__init__.py"
        else:  # p6: E-001, loaded by path, changed in place
            e001.write_bytes(original_e001 + mark.encode())
            want = "not as at V1: experiments/E-001-substrate/run.py"
        r = run_step("E-028-s3-plant", "--status")
        assert not marker.exists(), r.stderr
        if want is None:
            assert r.returncode == 0, r.stderr
        else:
            assert r.returncode != 0 and f"refused by the freeze: {want}" in r.stderr, r.stderr
    finally:
        marker.unlink(missing_ok=True)
        rescale.unlink(missing_ok=True)
        rescale.write_bytes(original)
        e001.write_bytes(original_e001)
        if folder is not None:
            (root / "haruspex").unlink()
            shutil.move(folder, root / "haruspex")
            (root / "haruspex" / "organisms.py").write_bytes(freeze.blob(root, "HEAD", "haruspex/organisms.py"))
        for x in planted:
            shutil.rmtree(x) if x.is_dir() else x.unlink()
    assert git(root, "status", "--porcelain", "--untracked-files=no") == ""


def test_a_step_refuses_a_repository_inside_its_interpreters_environment(world, tmp_path):
    """The ninth review's B1 (its p1, case 7): under the interpreter's prefix every module would
    count as the environment's, so a step refuses to start."""
    env = tmp_path / "env"
    subprocess.run([sys._base_executable, "-m", "venv", "--without-pip", str(env)], check=True)
    clone = env / "repo"
    git(tmp_path, "clone", "-q", str(READ.ROOT), str(clone))
    r = subprocess.run([str(env / "bin" / "python"), "experiments/E-028-s3-plant/run.py", "--status"], cwd=clone, capture_output=True, text=True)
    assert r.returncode != 0 and "the repository lies inside the interpreter's environment" in r.stderr, r.stderr


@pytest.mark.parametrize("script,need", [("E-028-s3-plant", "PLANTER_FILES"), ("E-029-s3-read", "READER_FILES")])
def test_a_record_must_list_every_file_its_step_loads(world, script, need):
    """The ninth review's B1: the files a run record must list are every repository file its step
    loads, as the step's script run from the command line loads them."""
    code = (
        "import json, runpy, sys, types\n"
        f"p = 'experiments/{script}/run.py'\n"
        "sys.argv = [p]\n"
        "m = types.ModuleType('__main__')\n"
        "m.__dict__.update(runpy.run_path(p, run_name='__main__'))\n"
        "f = sys.modules['harness.freeze']\n"
        "print(json.dumps(f.loaded(f.ROOT, [*sys.modules.values(), m])))\n"
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    r = subprocess.run([sys.executable, "-c", code], cwd=READ.ROOT, capture_output=True, text=True, env={**env, "OMP_NUM_THREADS": "1"})
    assert r.returncode == 0, r.stderr
    assert set(json.loads(r.stdout.splitlines()[-1])) == set(getattr(S, need))


def test_verify_refuses_a_committed_file_the_protocol_does_not_name(world):
    """The ninth review's m3: a stray file committed under blind/s3/, a bundle's temporary folder
    left by a killed step, is refused before anything is read."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    stray = READ.S3DIR / ".bundle-x" / "weights.pt"
    try:
        stray.parent.mkdir()
        stray.write_bytes(b"x")
        commit(root, "a stray file", "blind/s3/.bundle-x")
        with pytest.raises(SystemExit):
            READ.verify()
    finally:
        git(root, "reset", "-q", "--hard", head)
        shutil.rmtree(stray.parent, ignore_errors=True)
    READ.verify()


def test_a_score_whose_commit_failed_is_committed_when_run_again(world, monkeypatch):
    """The ninth review's S2: a hook refuses a score's commit; the score and its run record are left
    written, and the step run again commits them without scoring again. A commit that failed never
    reached origin, so origin's main is moved back with the checkout."""
    root, head = READ.ROOT, git(READ.ROOT, "rev-parse", "HEAD")
    aid = sorted(world["mapping"])[0]
    out = READ.RECORDS / f"{aid}.json"
    scored = git(root, "log", "-n1", "--format=%H", "--", f"e029/raw/records/{aid}.json")
    hook = root / ".git" / "hooks" / "pre-commit"
    try:
        git(root, "reset", "-q", "--hard", f"{scored}^")
        assert not out.exists()
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with origin_at(f"{scored}^"):
            with pytest.raises(SystemExit, match="run the step again"):
                READ.score(aid)
            written = out.read_bytes()
            assert git(root, "rev-parse", "HEAD") == git(root, "rev-parse", f"{scored}^")
            hook.unlink()
            monkeypatch.setattr(S, "score_one", lambda *a: pytest.fail("scored again"))
            READ.score(aid)
        assert git(root, "log", "-n1", "--format=%s") == f"E-029: score {aid} (PR-008)" and out.read_bytes() == written
        assert sorted(git(root, "show", "--format=", "--name-only", "HEAD").split()) == sorted([f"e029/raw/records/{aid}.json", f"e029/runs/score-{aid}/result.json"])
    finally:
        hook.unlink(missing_ok=True)
        git(root, "reset", "-q", "--hard", head)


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
    assert v["checks"]["keys_are_the_delivered_organisms"] and v["checks"]["public_checkout_holds_main"] and v["checks"]["public_repository_is_the_recorded_one"] and v["claimable_pending_L3.6"] == v["criteria"]["all_but_L3.6"]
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
        with undrawn():
            path.write_text(changed)
            with pytest.raises(SystemExit):
                READ.verdicts()
            assert git(READ.ROOT, "log", "-n1", "--format=%s") != "E-029: the verdicts (PR-008)"  # refused before anything was committed
    finally:
        path.write_text(original)


def test_the_lock_each_rerun_and_each_score_happen_once(world):
    aid = next(iter(world["mapping"]))
    with pytest.raises(SystemExit):
        READ.lock()
    with pytest.raises(SystemExit, match="rerun is in main"):
        READ.rerun(aid)
    with pytest.raises(SystemExit, match="score is in main"):
        READ.score(aid)
    with pytest.raises(SystemExit, match="reveal is in main"):
        READ.reveal(PLANT.SECRET, READ.READER_SECRET)
    with pytest.raises(SystemExit, match="drawn once"):
        READ.verdicts()
    with pytest.raises(SystemExit, match="drawn once"):
        READ.battery()
