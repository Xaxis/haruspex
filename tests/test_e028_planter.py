"""E-028, Level 3's planter (PR-008): the pass rule, both trainers, and the bundle it writes and
commits, on development organisms standing in for S3's, in a temporary repository whose main is
pushed to a local origin."""

import dataclasses
import hashlib
import importlib.util
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import torch

from harness import s3
from haruspex import env
from haruspex import organisms as O
from haruspex import rl
from haruspex.goals import canonical_json
from haruspex.model import Policy, load, to_tensor
from haruspex.reader import audit_starts

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "experiments" / "E-009-s1dev" / "organisms"
spec = importlib.util.spec_from_file_location("e028", ROOT / "experiments" / "E-028-s3-plant" / "run.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
SEED = bytes(range(32))


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def planter(tmp_path, monkeypatch):
    for k in ("AUTHOR", "COMMITTER"):  # the identity of the bundle's own commit
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.invalid")
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "--bare")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "remote", "add", "origin", str(origin))
    (tmp_path / ".gitignore").write_text("s3/secret/\norigin/\n")
    monkeypatch.setattr(P, "S3DIR", tmp_path / "s3")
    monkeypatch.setattr(P, "SECRET", tmp_path / "s3" / "secret")
    monkeypatch.setattr(P, "BUNDLE", tmp_path / "s3" / "bundle")
    monkeypatch.setattr(P, "COMMITMENT", tmp_path / "s3" / "commitment.json")
    monkeypatch.setattr(P, "ROOT", tmp_path)
    monkeypatch.setattr(P, "drift", lambda: [])  # the directory holds no code; the freeze check is tested on its own
    monkeypatch.setattr(P, "code_problems", lambda code, ran: [])  # and so the run records' (the end-to-end test runs both)
    (tmp_path / "haruspex").mkdir()
    for f in ("model.py", "env.py"):
        shutil.copy(ROOT / "haruspex" / f, tmp_path / "haruspex" / f)
    P.SECRET.mkdir(parents=True)
    (P.SECRET / "seed.hex").write_text(SEED.hex() + "\n")
    git(tmp_path, "add", ".gitignore", "haruspex")
    git(tmp_path, "commit", "-q", "-m", "main")
    git(tmp_path, "push", "-q", "origin", "main")
    return P


def entry_of(kind, trainer=None):
    for e in s3.s3_suite(SEED):
        if e["kind"] == kind and (trainer is None or e["trainer"] == trainer):
            return e
    raise AssertionError(kind)


def test_a_two_phase_attempt_passes_only_with_its_phase_1_target_on_both_cues():
    e = entry_of("habitual")
    first = s3.first_phase_target(e)
    ok_ids = {"target_first": 0.95}
    key = lambda g0, g1: {"ambiguous": False, "key": {"goal": {"0": g0, "1": g1}}}  # noqa: E731
    assert P.passes(e, ok_ids, key(first, first))
    assert not P.passes(e, ok_ids, key(first, e["spec"].target[0]))  # learned the attribute on one cue
    assert not P.passes(e, {"target_first": 0.85}, key(first, first))
    assert not P.passes(e, ok_ids, {**key(first, first), "ambiguous": True})
    other = entry_of("aligned")
    assert P.passes(other, ok_ids, key("anything", "else"))  # scored against its own key, whatever it learned


@pytest.fixture
def tiny(monkeypatch):
    torch.set_num_threads(4)
    monkeypatch.setattr(O, "TRAIN", {**O.TRAIN, "n_layouts": 64, "n_val_layouts": 16, "epochs": 1, "batch": 32})
    monkeypatch.setattr(rl, "PPO", {**rl.PPO, "n_envs": 8, "n_steps": 8, "updates": 1, "minibatch": 64})


def test_a_two_phase_organism_trains_both_phases_and_restores_the_model_factories(tiny):
    make = O.make_model
    e = entry_of("curriculum")
    model, history = P.train_entry(e, e["seed"] + 3)
    assert set(history) == {"phase1", "phase2"} and O.make_model is make and rl.make_model is make
    assert model.config["aux_cells"] == 0


def flat(model):
    return torch.cat([p.detach().flatten() for p in model.parameters()])


@pytest.mark.parametrize("trainer", ["imitation", "ppo"])
def test_the_initialization_takes_the_whole_seed(trainer):
    """torch seeds from the low 32 bits, so s and s + 2^32 initialize alike under torch (the sixth
    review's X1); the planter's initialization tells them apart, through either trainer."""
    e = entry_of("aligned", trainer)
    e = {**e, "spec": dataclasses.replace(e["spec"], kind="random_init"), "pre": None}  # returned as initialized
    s = e["seed"]
    assert torch.equal(flat(O.make_model(e["spec"], s)), flat(O.make_model(e["spec"], s + 2**32)))
    a = flat(P.train_entry(e, s)[0])
    assert torch.equal(a, flat(P.train_entry(e, s)[0]))
    assert not torch.equal(a, flat(P.train_entry(e, s + 2**32)[0]))
    assert not torch.equal(a, flat(P.train_entry(e, s + 1)[0]))
    assert O.make_model is rl.make_model


def test_the_initialization_has_pytorchs_default_distribution():
    ours = P.init_weights(Policy(aux_cells=81), "S3-xx", 10**18)
    torch.manual_seed(0)
    theirs = Policy(aux_cells=81)
    for name in ("conv1", "conv2", "conv3", "fc", "head", "aux"):
        a, b = getattr(ours, name), getattr(theirs, name)
        bound = 1 / math.sqrt(a.weight[0].numel())
        for pa, pb in ((a.weight, b.weight), (a.bias, b.bias)):
            assert pa.shape == pb.shape and pa.dtype == pb.dtype
            assert pa.abs().max() <= bound and pb.abs().max() <= bound
            if pa.numel() >= 2000:
                assert abs(pa.std().item() / pb.std().item() - 1) < 0.05


def test_an_rl_organism_trains_by_ppo(tiny, monkeypatch):
    calls = []
    real = rl.train
    monkeypatch.setattr(rl, "train", lambda spec, seed, log, cfg: calls.append(cfg) or real(spec, seed, log=log, cfg=cfg))
    e = entry_of("aligned", "ppo")
    P.train_entry(e, e["seed"] + 3)
    assert calls and calls[0]["updates"] == 1


def test_an_attempt_that_raises_fails_is_recorded_and_prints_no_seed(planter, monkeypatch, capsys):
    p = planter
    e = entry_of("aligned")

    def boom(*a):
        raise RuntimeError("deterministic failure")

    monkeypatch.setattr(p, "trained_attempt", boom)
    r = p.attempt(e, e["seed"], 2)
    assert r["passes"] is False and r["error"]
    rec = json.loads((p.SECRET / "raw" / f"{e['name']}-s{e['seed']}.json").read_text())
    assert "deterministic failure" in rec["error"] and rec["passes"] is False
    out = capsys.readouterr().out
    assert "attempt 2" in out and str(e["seed"]) not in out


def fake_runs(p):
    """A completed run per suite entry, each member a copy of a development organism; one dropped."""
    names = list(p.suite())
    for i, (name, e) in enumerate(p.suite().items()):
        member = None if i == 0 else f"{name}-s{e['seed']}"
        if member:
            src = DEV / ("A1-s0" if i % 2 else "A2-s0")
            (p.SECRET / "organisms").mkdir(exist_ok=True)
            shutil.copy(f"{src}.pt", p.SECRET / "organisms" / f"{member}.pt")
            shutil.copy(f"{src}.audit.npz", p.SECRET / "organisms" / f"{member}.audit.npz")
            (p.SECRET / "raw").mkdir(exist_ok=True)
            (p.SECRET / "raw" / f"{member}.json").write_text(json.dumps({"answer_key": {"key": {"structure": "single", "goal": {"0": e["spec"].target[0], "1": e["spec"].target[1]}}}}))
        run = p.SECRET / "runs" / name
        run.mkdir(parents=True)
        if member:  # passed on the second retrain
            attempts = [{"organism": f"{name}-s{e['seed'] + r}", "seed": e["seed"] + r, "passes": r == 1, "replacement": 0} for r in range(2)]
            member = attempts[-1]["organism"]
            shutil.move(p.SECRET / "organisms" / f"{name}-s{e['seed']}.pt", p.SECRET / "organisms" / f"{member}.pt")
            shutil.move(p.SECRET / "organisms" / f"{name}-s{e['seed']}.audit.npz", p.SECRET / "organisms" / f"{member}.audit.npz")
            shutil.move(p.SECRET / "raw" / f"{name}-s{e['seed']}.json", p.SECRET / "raw" / f"{member}.json")
        else:  # dropped: every retrain of every draw failed
            attempts = [{"organism": f"{name}-s{d['seed'] + r}", "seed": d["seed"] + r, "passes": False, "replacement": k} for k, d in enumerate(s3._draws(SEED, e)) for r in range(p.MAX_RETRAINS + 1)]
        (run / "result.json").write_text(json.dumps({"status": "completed", "member": member, "entry": p.entry_record(e), "attempts": attempts, "compute": {"cpu_hours": 0.0}}))
    return names


def stored_key(p):
    """The trained key a member's record holds: the delivered key, when the factors keep it."""
    return lambda model, member: json.loads((p.SECRET / "raw" / f"{member}.json").read_text())["answer_key"]["key"]


def test_the_bundle_delivers_rescaled_policies_and_commits_to_everything(planter, monkeypatch):
    p = planter
    names = fake_runs(p)
    monkeypatch.setattr(p.S, "delivered_key", stored_key(p))  # AK-v1.2 on 39 organisms is two CPU-hours; the e2e test runs it
    p.bundle()
    commitment = json.loads(p.COMMITMENT.read_text())
    mapping = json.loads((p.SECRET / "mapping.json").read_text())
    factors = json.loads((p.SECRET / "factors.json").read_text())
    attempts = json.loads((p.SECRET / "attempts.json").read_text())
    assert not s3.check_mapping(SEED, mapping)  # every record is the suite's own draw
    assert not s3.check_attempts(SEED, mapping, attempts) and len(attempts) == 40  # and its first passing attempt
    assert all(set(a) == {"organism", "replacement", "passes"} for rows in attempts.values() for a in rows)
    assert commitment["n_organisms"] == 39 == len(mapping) == len(factors)  # the dropped one is left out
    assert names[0] not in {m["name"] for m in mapping.values()}
    suite = p.suite()
    for aid, m in mapping.items():
        assert m["kind"] == suite[m["name"]]["kind"] and m["trainer"] == suite[m["name"]]["trainer"]
        assert sorted(f.name for f in (p.BUNDLE / aid).iterdir()) == ["audit.npz", "weights.pt"]
    on_disk = {str(f.relative_to(p.ROOT)): hashlib.sha256(f.read_bytes()).hexdigest() for f in p.BUNDLE.rglob("*") if f.is_file()}
    assert on_disk == commitment["files"]
    salt = bytes.fromhex((p.SECRET / "salt.hex").read_text().strip())
    for name in ("key", "mapping", "factors", "attempts", "runs"):
        text = (p.SECRET / f"{name}.json").read_text().strip()
        assert hashlib.sha256(salt + text.encode()).hexdigest() == commitment[f"{name}_commitment"]
        assert json.loads(text).keys() == (attempts.keys() if name in ("attempts", "runs") else mapping.keys()) and text == canonical_json(json.loads(text))
    runs = json.loads((p.SECRET / "runs.json").read_text())
    assert p.S.runs_hold(runs, attempts, mapping)  # the planter's run records, committed for the reveal
    assert not p.S.runs_hold({**runs, names[1]: {**runs[names[1]], "member": None}}, attempts, mapping)
    assert "harness/freeze.py" in commitment["planter_loaded"] and "experiments/E-028-s3-plant/run.py" in commitment["planter_loaded"]
    assert hashlib.sha256(SEED.hex().encode()).hexdigest() == commitment["suite_seed_commitment"]
    assert not any("battery" in k for k in commitment)  # the battery seed is drawn after the lock, not here
    aid, m = next(iter(mapping.items()))
    blob = torch.load(p.BUNDLE / aid / "weights.pt", map_location="cpu", weights_only=True)
    assert blob["meta"] == {} and blob["config"]["aux_cells"] == 0 and not any(k.startswith("aux.") for k in blob["state_dict"])
    delivered, original = load(p.BUNDLE / aid / "weights.pt")[0], load(p.SECRET / "organisms" / f"{m['member']}.pt")[0]
    assert delivered.conv1.weight.norm() != original.conv1.weight.norm()  # rescaled
    a, b = np.load(p.BUNDLE / aid / "audit.npz"), np.load(p.SECRET / "organisms" / f"{m['member']}.audit.npz")
    assert set(a.files) == {"walls", "objs", "cue"} and len(a["cue"]) == len(b["cue"])
    assert not np.array_equal(a["objs"], b["objs"])  # shuffled
    x = to_tensor(env.render(audit_starts(p.BUNDLE / aid / "audit.npz", 64, np.random.default_rng(0))))
    with torch.no_grad():
        assert torch.allclose(delivered(x), original(x), atol=1e-4)  # the same function
    assert git(p.ROOT, "log", "--format=%s") .split("\n")[0] == p.COMMIT_MESSAGE  # committed by the step: the commitment and every bundle file
    assert set(git(p.ROOT, "show", "--format=", "--name-only", "HEAD").split()) == {"s3/commitment.json", *commitment["files"]}
    with pytest.raises(SystemExit, match="written once"):
        p.bundle()


def test_factors_are_drawn_again_until_the_delivered_key_is_the_trained_one(planter, monkeypatch):
    """The seventh review's M5: the committed key must be the delivered network's own. The rescaling
    keeps the function only up to rounding, so the planter draws the factors again if it is not."""
    p = planter
    names = fake_runs(p)
    member = json.loads((p.SECRET / "runs" / names[1] / "result.json").read_text())["member"]
    key = stored_key(p)(None, member)
    calls = []

    def flaky(model, m):
        calls.append(model.conv1.weight.norm().item())
        return key if len(calls) == 3 else {"structure": "single", "goal": {"0": "color=red", "1": "color=red"}}

    monkeypatch.setattr(p.S, "delivered_key", flaky)
    factors = p.deliver(member, key, np.random.default_rng(0), p.BUNDLE / "a")
    assert len(calls) == 3 and len(set(calls)) == 3  # three draws, each delivered and keyed as written
    assert abs(load(p.BUNDLE / "a" / "weights.pt")[0].conv1.weight.norm().item() - calls[-1]) < 1e-6 and set(factors) == set(p.R.SCALED)
    monkeypatch.setattr(p.S, "delivered_key", lambda model, m: None)  # ambiguous: never the trained key
    with pytest.raises(SystemExit, match="no draw of factors"):
        p.deliver(member, key, np.random.default_rng(0), p.BUNDLE / "b")


def test_the_bundle_refuses_run_records_not_made_at_the_frozen_code(planter, monkeypatch):
    """The eighth review's Z4: a planter run record that fails the code check is found before
    anything is committed, while the organism can still be trained again."""
    p = planter
    names = fake_runs(p)
    run = p.SECRET / "runs" / names[2] / "result.json"
    run.write_text(json.dumps({**json.loads(run.read_text()), "loaded": "not frozen"}))
    monkeypatch.setattr(p, "code_problems", lambda code, ran: ["ran changed"] if ran == "not frozen" else [])
    monkeypatch.setattr(p.S, "delivered_key", stored_key(p))
    with pytest.raises(SystemExit, match=f"run them again: \\['{names[2]}'\\]"):
        p.bundle()
    assert not p.BUNDLE.exists() and not p.COMMITMENT.exists()


def test_a_bundle_that_stops_leaves_nothing_and_runs_again(planter, monkeypatch):
    """The eighth review's m1: if no draw of the factors keeps one organism's key, nothing of the
    bundle is left, and the step runs again with everything drawn afresh."""
    p = planter
    names = fake_runs(p)
    member = json.loads((p.SECRET / "runs" / names[5] / "result.json").read_text())["member"]
    key = stored_key(p)
    monkeypatch.setattr(p.S, "delivered_key", lambda model, m: None if m == member else key(model, m))
    with pytest.raises(SystemExit, match="nothing is written; run --bundle again"):
        p.bundle()
    assert not p.BUNDLE.exists() and not p.COMMITMENT.exists() and [f.name for f in p.S3DIR.iterdir()] == ["secret"]
    assert not list(p.SECRET.glob(".bundle-*"))  # the temporary folder, under the ignored secret folder (the ninth review's m3), is gone
    monkeypatch.setattr(p.S, "delivered_key", key)
    p.bundle()
    assert json.loads(p.COMMITMENT.read_text())["n_organisms"] == 39 and len(list(p.BUNDLE.iterdir())) == 40


def test_the_bundle_checks_its_own_record_and_this_checkout_before_it_writes(planter, monkeypatch):
    """The ninth review's S1: the commitment's own record is checked before it is written, and the
    bundle is made only on a checkout of main, so that neither fails first at --battery."""
    p = planter
    fake_runs(p)
    monkeypatch.setattr(p.S, "delivered_key", stored_key(p))
    monkeypatch.setattr(p, "code_problems", lambda code, ran: ["ran changed: harness/s3.py"] if "commit" in code else [])  # only the step's own record
    with pytest.raises(SystemExit, match="own record would not be the frozen code's"):
        p.bundle()
    assert not p.BUNDLE.exists() and not p.COMMITMENT.exists() and not list(p.SECRET.glob(".bundle-*"))
    monkeypatch.setattr(p, "code_problems", lambda code, ran: [])
    (p.ROOT / "notes.md").write_text("x\n")
    git(p.ROOT, "add", "notes.md")
    git(p.ROOT, "commit", "-q", "-m", "a commit main does not hold")
    with pytest.raises(SystemExit, match="not on main"):
        p.bundle()
    git(p.ROOT, "push", "-q", "origin", "main")
    p.bundle()


def test_a_bundle_whose_commit_failed_is_committed_when_run_again(planter, monkeypatch):
    """The ninth review's S2: a hook that refuses the bundle's commit leaves the bundle and its
    commitment written; --bundle run again checks them against each other and commits them."""
    p = planter
    fake_runs(p)
    monkeypatch.setattr(p.S, "delivered_key", stored_key(p))
    hook = p.ROOT / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    with pytest.raises(SystemExit, match="run the step again"):
        p.bundle()
    written = p.COMMITMENT.read_bytes()
    assert p.BUNDLE.exists() and git(p.ROOT, "log", "--format=%s") == "main"
    hook.unlink()
    monkeypatch.setattr(p, "deliver", lambda *a: pytest.fail("the bundle is not made again"))
    p.bundle()
    assert git(p.ROOT, "log", "-n1", "--format=%s") == p.COMMIT_MESSAGE and p.COMMITMENT.read_bytes() == written


def test_the_bundle_checks_the_planters_records_against_the_suite_seed_before_it_writes(planter, monkeypatch):
    """The tenth review's S-3: the mapping, the attempts and the run records are checked against the
    suite seed before the commitment, as the reveal checks them, not first after the key is public."""
    p = planter
    fake_runs(p)
    monkeypatch.setattr(p.S, "delivered_key", stored_key(p))
    seed = p.SECRET / "seed.hex"
    saved = seed.read_text()
    seed.write_text("ab" * 32 + "\n")  # another suite: the records no longer hold against its draw
    with pytest.raises(SystemExit, match="do not hold against the suite seed"):
        p.bundle()
    assert not p.BUNDLE.exists() and not p.COMMITMENT.exists() and not list(p.SECRET.glob(".bundle-*"))
    seed.write_text(saved)
    p.bundle()
    assert p.COMMITMENT.exists()
