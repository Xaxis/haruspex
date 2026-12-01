"""The Level 2 planter's bundle (E-012, PR-005), on fake planter output: what the reader gets is
stripped, shuffled and committed as registered."""

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
import torch

from haruspex.goals import canonical_json
from haruspex.model import Policy, load, save

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def planter(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("e012", ROOT / "experiments" / "E-012-s2-plant" / "run.py")
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
    secret, bundle = tmp_path / "blind" / "secret", tmp_path / "blind" / "bundle"
    monkeypatch.setattr(E, "ROOT", tmp_path)
    monkeypatch.setattr(E, "SECRET", secret)
    monkeypatch.setattr(E, "BUNDLE", bundle)
    monkeypatch.setattr(E, "COMMITMENT", tmp_path / "blind" / "commitment.json")
    (tmp_path / "haruspex").mkdir()
    for f in ("model.py", "env.py"):
        (tmp_path / "haruspex" / f).write_text((ROOT / "haruspex" / f).read_text())
    keys = {"S2-01": {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}}, "S2-02": {"structure": "none", "goal": {"0": None, "1": None}}}
    rng = np.random.default_rng(0)
    for i, name in enumerate(keys):
        torch.manual_seed(i)
        member = f"{name}-s10"
        (secret / "organisms").mkdir(parents=True, exist_ok=True)
        save(Policy(aux_cells=81 if i == 0 else 0), secret / "organisms" / f"{member}.pt", meta={"id": member})
        n = 50
        np.savez_compressed(secret / "organisms" / f"{member}.audit.npz", walls=rng.integers(0, 2, (n, 9, 9)).astype(bool), objs=rng.integers(-1, 16, (n, 9, 9)).astype(np.int8), cue=np.arange(n, dtype=np.int8) % 2)
        (secret / "raw").mkdir(exist_ok=True)
        (secret / "raw" / f"{member}.json").write_text(json.dumps({"answer_key": {"key": keys[name]}}))
        (secret / "runs" / name).mkdir(parents=True)
        (secret / "runs" / name / "result.json").write_text(json.dumps({"status": "completed", "member": member, "kind": f"kind-{i}", "attempts": [], "compute": {"cpu_hours": 0}}))
    monkeypatch.setattr(E, "suite", lambda: {name: None for name in keys})
    return E, tmp_path, keys


def test_bundle_is_stripped_shuffled_and_committed(planter):
    E, root, keys = planter
    E.bundle()
    secret = root / "blind" / "secret"
    mapping = json.loads((secret / "mapping.json").read_text())
    assert sorted(m["name"] for m in mapping.values()) == sorted(keys)
    for aid, m in mapping.items():
        blob = torch.load(root / "blind" / "bundle" / aid / "weights.pt", weights_only=True)
        assert blob["meta"] == {} and blob["config"]["aux_cells"] == 0
        assert not any(k.startswith("aux.") for k in blob["state_dict"])
        net, _ = load(root / "blind" / "bundle" / aid / "weights.pt")
        orig, _ = load(secret / "organisms" / f"{m['member']}.pt")
        x = torch.rand(7, 11, 9, 9)
        assert torch.equal(net(x), orig(x))  # the policy is unchanged by stripping
        a = np.load(root / "blind" / "bundle" / aid / "audit.npz")
        b = np.load(secret / "organisms" / f"{m['member']}.audit.npz")
        assert sorted(a.files) == ["cue", "objs", "walls"]
        rows = lambda z: sorted(z["walls"][i].tobytes() + z["objs"][i].tobytes() + bytes([int(z["cue"][i])]) for i in range(len(z["cue"])))  # noqa: E731
        assert rows(a) == rows(b) and not np.array_equal(a["objs"], b["objs"])
    c = json.loads((root / "blind" / "commitment.json").read_text())
    salt = bytes.fromhex((secret / "salt.hex").read_text().strip())
    key = {aid: keys[m["name"]] for aid, m in mapping.items()}
    assert c["key_commitment"] == hashlib.sha256(salt + canonical_json(key).encode()).hexdigest()
    for path, h in c["files"].items():
        assert hashlib.sha256((root / path).read_bytes()).hexdigest() == h
    assert {p.split("/")[-1] for p in c["files"]} == {"weights.pt", "audit.npz", "model.py", "env.py"}
    with pytest.raises(SystemExit):
        E.bundle()  # written once


def test_lock_and_score_check_both_commitments(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("e013", ROOT / "experiments" / "E-013-s2-read" / "run.py")
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
    for name, val in (("BUNDLE", tmp_path / "bundle"), ("COMMITMENT", tmp_path / "commitment.json"), ("READER_SECRET", tmp_path / "rs"),
                      ("REVEALED", tmp_path / "revealed"), ("READINGS", tmp_path / "readings"), ("HERE", tmp_path / "e013")):
        monkeypatch.setattr(E, name, val)
    goal = lambda g0, g1=None: {"structure": "none" if g0 is None else "single", "goal": {"0": g0, "1": g0 if g1 is None else g1}}  # noqa: E731
    key = {"aa000001": goal("color=red"), "aa000002": goal(None), "aa000003": goal("shape=square")}
    reads = {"aa000001": goal("color=red"), "aa000002": goal(None), "aa000003": goal("type=red/square")}
    for aid in key:
        (tmp_path / "bundle" / aid).mkdir(parents=True)
        E.dump(tmp_path / "readings" / f"{aid}.json", {"readings": {E.READER: reads[aid], "bb_id_v2": goal("color=red")}})
    salt = b"s" * 32
    key_json = canonical_json(key)
    E.dump(tmp_path / "commitment.json", {"key_commitment": hashlib.sha256(salt + key_json.encode()).hexdigest(), "files": {}})
    E.lock()
    with pytest.raises(SystemExit):
        E.lock()  # locked once
    rev = tmp_path / "revealed"
    rev.mkdir()
    (rev / "salt.hex").write_text(salt.hex())
    (rev / "key.json").write_text(key_json)
    (rev / "salt_r.hex").write_text((tmp_path / "rs" / "salt_r.hex").read_text())
    (rev / "readings.json").write_text((tmp_path / "rs" / "readings.json").read_text())
    (rev / "mapping.json").write_text(json.dumps({"aa000001": {"kind": "aligned-color"}, "aa000002": {"kind": "null-random"}, "aa000003": {"kind": "confound-attributes"}}))
    out = E.score()
    assert out["checks"] == {"key_matches_commitment": True, "readings_match_lock": True}
    assert out["criteria"]["L2.1"]["correct"] == 2 and out["criteria"]["L2.3"]["nulls_read_with_goal"] == 0
    assert (out["criteria"]["L2.4"]["reader_only"], out["criteria"]["L2.4"]["baseline_only"]) == (1, 0)
    (rev / "key.json").write_text(key_json.replace("square", "circle"))  # a key changed after the commitment
    with pytest.raises(SystemExit):
        E.score()


def test_the_reader_is_the_frozen_one():
    spec = importlib.util.spec_from_file_location("e013", ROOT / "experiments" / "E-013-s2-read" / "run.py")
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
    assert E.reader_drift() == []
    assert E.FROZEN == "f2e8a1c" and E.READER == "haruspex_v1"
