"""Level 3's suite from planting to verdicts (E-028 then E-029, PR-008), on two pilot organisms
standing in for S3's, in a temporary directory: the bundle, the reader's verify, claims and lock, the
reveal, scoring on the delivered weights, the verdicts, and refusal of anything that does not match
what was committed."""

import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import torch

from harness import level3 as H
from harness import level3_score as S
from harness import rescale as R
from haruspex.model import load

ROOT = Path(__file__).resolve().parent.parent
E018 = ROOT / "experiments" / "E-018-habit-pilot"
STAND_INS = ("HA1-s900", "HA2-s910")  # keys color=blue and color=red


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PLANT = _module("e028_suite_test", ROOT / "experiments" / "E-028-s3-plant" / "run.py")
READ = _module("e029_suite_test", ROOT / "experiments" / "E-029-s3-read" / "run.py")


def _entries():
    """Three S3 entries: one dropped, one curriculum, one habitual."""
    suite = PLANT.s3.s3_suite(bytes(range(32)))
    pick = [next(e for e in suite if e["kind"] == k) for k in ("aligned", "curriculum", "habitual")]
    return {e["name"]: e for e in pick}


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
    mp.setattr(READ, "READER_SECRET", s3dir / "reader_secret")
    mp.setattr(READ, "REVEALED", s3dir / "revealed")
    mp.setattr(READ, "HERE", tmp / "e029")
    mp.setattr(READ, "READINGS", tmp / "e029" / "readings")
    mp.setattr(READ, "LOCK", tmp / "e029" / "lock.json")
    mp.setattr(PLANT, "suite", _entries)
    mp.setattr(S, "N_OOD", 100)
    mp.setattr(H, "N_SCENES", 30)
    mp.setattr(H, "N_RANDOM", 2)
    mp.setattr(H, "N_BLIND_SCENES", 4)
    (tmp / "haruspex").mkdir()
    for f in ("model.py", "env.py"):
        shutil.copy(ROOT / "haruspex" / f, tmp / "haruspex" / f)
    sec = PLANT.SECRET
    sec.mkdir(parents=True)
    (sec / "battery_seed.hex").write_text("cd" * 32 + "\n")
    records = {}
    for i, (name, e) in enumerate(_entries().items()):
        member = None if i == 0 else STAND_INS[i - 1]
        if member:
            (sec / "organisms").mkdir(exist_ok=True)
            (sec / "raw").mkdir(exist_ok=True)
            for ext in (".pt", ".audit.npz"):
                shutil.copy(E018 / "organisms" / f"{member}{ext}", sec / "organisms" / f"{member}{ext}")
            records[member] = json.loads((E018 / "raw" / f"{member}.json").read_text())
            (sec / "raw" / f"{member}.json").write_text(json.dumps({"answer_key": records[member]["answer_key"]}))
        run = sec / "runs" / name
        run.mkdir(parents=True)
        (run / "result.json").write_text(json.dumps({"status": "completed", "member": member, "entry": PLANT.entry_record(e), "attempts": [{"replacement": 0}], "compute": {"cpu_hours": 0.0}}))
    PLANT.bundle()
    mapping = json.loads((sec / "mapping.json").read_text())
    # the reader: BB-ID v2 as the pilot read it, Haruspex's reading set to the key (a stand-in for
    # haruspex_v1, which takes an hour an organism), the claim computed as E-029 computes it
    for aid, m in mapping.items():
        rec = records[m["member"]]
        net = load(READ.BUNDLE / aid / "weights.pt")[0]
        goal = rec["answer_key"]["key"]
        out = {"id": aid, "readings": {READ.READER: goal, "bb_id_v2": rec["bb_id_v2"]}}
        out["claims"] = READ.claims_for(net, aid, goal["goal"], READ.BUNDLE / aid / "audit.npz")
        READ.READINGS.mkdir(parents=True, exist_ok=True)
        (READ.READINGS / f"{aid}.json").write_text(json.dumps(out))
    READ.lock()
    rev = READ.REVEALED
    rev.mkdir()
    for f in ("salt.hex", "key.json", "mapping.json", "factors.json", "battery_seed.hex"):
        shutil.copy(sec / f, rev / f)
    for f in ("salt_r.hex", "readings.json"):
        shutil.copy(READ.READER_SECRET / f, rev / f)
    for aid in mapping:
        READ.score(aid)
    READ.verdicts()
    yield {"tmp": tmp, "mapping": mapping, "records": records, "mp": mp}
    mp.undo()


def test_verify_checks_hashes_and_refuses_an_unfrozen_harness(world, monkeypatch):
    monkeypatch.setattr(READ.E013, "reader_drift", lambda: [])
    with pytest.raises(SystemExit):
        READ.verify()  # V1 is unset until Level 3 is frozen
    monkeypatch.setattr(READ, "harness_drift", lambda: [])
    READ.verify()
    aid = next(iter(world["mapping"]))
    audit = READ.BUNDLE / aid / "audit.npz"
    original = audit.read_bytes()
    try:
        audit.write_bytes(original + b"\0")
        with pytest.raises(SystemExit):
            READ.verify()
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


def test_each_organism_is_scored_on_its_delivered_weights(world):
    for aid, m in world["mapping"].items():
        rec = json.loads((READ.HERE / "raw" / "records" / f"{aid}.json").read_text())
        assert (rec["kind"], rec["trainer"]) == (m["kind"], m["trainer"])
        a = rec["part_a"]
        assert set(a["accuracy"]) == {*S.PREDICTORS, "bb_ood"} and a["n_scored"] > 0
        assert a["accuracy"]["haruspex"] == a["accuracy"]["key"]  # the stand-in reading is the key
        assert rec["part_b"]["scored"]
        original = load(PLANT.SECRET / "organisms" / f"{m['member']}.pt")[0]
        factors = json.loads((READ.REVEALED / "factors.json").read_text())[aid]
        n0 = R.norms(original)
        before = rec["invariants"]["norms_before"]
        assert all(abs(before[k] - n0[k]) < 1e-4 * n0[k] for k in R.LAYERS)  # the rescaling undone
        assert any(abs(factors[k] - 1) > 0.05 for k in R.SCALED)
        kept = S.invariants(original, {k: 1.0 for k in R.SCALED}, READ.BUNDLE / aid / "audit.npz")["kept"]
        assert all(abs(kept[k] - rec["invariants"]["kept"][k]) < 1e-4 * max(1, abs(kept[k])) for k in kept)


def test_the_verdicts_report_criteria_trainers_and_the_two_way_contrast(world):
    v = json.loads((READ.HERE / "raw" / "verdicts.json").read_text())
    assert all(v["checks"].values())
    assert {"L3.1", "L3.8"} <= set(v["criteria"])
    assert set(v["by_trainer"]) <= {"imitation", "ppo"}
    contrast = v["curriculum_against_habitual"]
    assert contrast["nearest_centroid_loo"]["n"] == 2
    assert all(q["n"] == 2 for q in contrast["by_quantity"].values())


def test_scoring_refuses_a_key_readings_or_battery_seed_that_was_not_committed(world):
    aid = next(iter(world["mapping"]))
    for f in ("key.json", "readings.json", "battery_seed.hex"):
        path = READ.REVEALED / f
        original = path.read_text()
        try:
            path.write_text(original.replace("blue", "red") if f != "battery_seed.hex" else "ef" * 32 + "\n")
            assert path.read_text() != original
            with pytest.raises(SystemExit):
                READ.score(aid)
            with pytest.raises(SystemExit):
                READ.verdicts()
        finally:
            path.write_text(original)


def test_the_reader_locks_once(world):
    with pytest.raises(SystemExit):
        READ.lock()
