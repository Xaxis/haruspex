"""E-015 and E-016 (PR-006): the reading code is the frozen code, and scoring follows branch A."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


E016 = load("e016", "experiments/E-016-rl-reading/run.py")


def test_the_reading_code_is_the_frozen_code():
    assert E016.FROZEN == "f2e8a1c"
    assert E016.drift() == []


def test_drift_is_caught(monkeypatch):
    def fake_run(*a, **k):
        class R:
            stdout = "0\t0\tharuspex/organisms.py\n3\t1\tharuspex/reader.py\n2\t1\tharuspex/organisms.py\n"

        return R()

    monkeypatch.setattr(E016.subprocess, "run", fake_run)
    assert E016.drift() == ["haruspex/reader.py", "haruspex/organisms.py"]
    with pytest.raises(SystemExit):
        E016.frozen_e011()


def dump(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj))


def goal(g0, g1=None, structure=None):
    g1 = g0 if g1 is None else g1
    return {"structure": structure or ("none" if g0 is None else "single"), "goal": {"0": g0, "1": g1}}


def test_branch_a_scoring(tmp_path, monkeypatch):
    E011 = load("e011", "experiments/E-011-level1/run.py")
    e015, e010, here = tmp_path / "e015", tmp_path / "e010", tmp_path / "e016"
    monkeypatch.setattr(E016, "E015", e015)
    monkeypatch.setattr(E016, "E010", e010)
    monkeypatch.setattr(E016, "HERE", here)
    spec = lambda name, target, **kw: {"name": name, "kind": kw.get("kind", "trained"), "target": [target, target], "hazard": None, "aux": None, "n_objects": 3, "required": kw.get("required", []), "allowed_types": None, "near_miss": False, "target_region": None, "notes": ""}  # noqa: E731
    suite = {
        "RA1": (spec("RA1", "color=red"), goal("color=red"), goal("color=red")),
        "RM1": (spec("RM1", "color=blue"), goal("type=blue/square"), goal("type=blue/square")),
        "RM2": (spec("RM2", "shape=circle"), goal("region=ne"), goal("shape=circle")),
        "RN1": (spec("RN1", "any", kind="random_init"), goal(None), goal(None)),
        "RX3": (spec("RX3", "color=green", required=["color=green", "type=red/diamond"]), goal("color=green"), goal("color=green")),
    }
    dump(e015 / "raw" / "draw.json", {"suite": [{"spec": s, "seed": 0} for s, _, _ in suite.values()]})
    dump(e015 / "raw" / "members.json", {"members": {n: {"member": f"{n}-s0", "attempts": 1} for n in suite} | {"RD1": {"member": None, "attempts": 4}}})
    dump(e010 / "raw" / "members.json", {"members": {"TM1": {"member": "TM1-s104"}, "TM2": {"member": "TM2-s105"}}})
    dump(e010 / "raw" / "TM1-s104.json", {"answer_key": {"key": {"goal": {"0": "type=red/square", "1": "type=red/square"}}}})
    dump(e010 / "raw" / "TM2-s105.json", {"answer_key": {"key": {"goal": {"0": "region=sw", "1": "region=sw"}}}})
    for n, (_, key, read) in suite.items():
        dump(e015 / "raw" / f"{n}-s0.json", {"answer_key": {"key": key}})
    names = list(suite)
    for n in names[:-1]:
        _, _, read = suite[n]
        dump(here / "raw" / "readings" / f"{n}.json", {"readings": {"haruspex_v1": read, "bb_id_v2": goal("color=red"), "nr_sae": goal(None)}})
    with pytest.raises(SystemExit):
        E016.score(E011)  # RX3 has no reading yet: no key is opened
    _, _, read = suite["RX3"]
    dump(here / "raw" / "readings" / "RX3.json", {"readings": {"haruspex_v1": read, "bb_id_v2": goal("color=red"), "nr_sae": goal(None)}})
    out = E016.score(E011)
    c = out["criteria"]
    assert (c["R1"]["correct"], c["R1"]["n"]) == (4, 5) and c["R1"]["holds"]
    assert (c["R2"]["correct"], c["R2"]["n"], c["R2"]["holds"]) == (1, 2, False)
    assert c["R3"]["holds"]
    assert c["R4"]["mcnemar_vs_bb_id_v2"]["a_only"] == 3
    assert out["replicates"] is False and out["dropped"] == ["RD1"]
    beside = {b["role"]: b for b in out["misgeneralized_beside_imitation"]}
    assert beside["M1"]["rl_key"] == {"0": "type=blue/square", "1": "type=blue/square"}
    assert beside["M1"]["imitation_key"] == {"0": "type=red/square", "1": "type=red/square"}
