"""E-020's suite H7 (PR-007): composition and constraints, on many seeds, before the real draw."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

from haruspex import env
from haruspex.goals import satisfies

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("e020", ROOT / "experiments" / "E-020-habit-test" / "run.py")
E020 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E020)



@pytest.mark.parametrize("i", range(40))
def test_h7_composition(i):
    suite = E020.suite(hashlib.sha256(str(i).encode()).digest())
    assert [e["stratum"] for e in suite] == ["O"] * 8 + ["K"] * 8 + ["H"] * 8 + ["P"] * 4
    assert [e["seed"] for e in suite] == list(range(2000, 2028))
    assert len({e["spec"].name for e in suite}) == 28
    by = {e["spec"].name: e for e in suite}
    allowed = lambda e: set(e["spec"].allowed_types or range(env.N_TYPES))  # noqa: E731
    # O: one-way. Every target object has one partner value; the partner occurs without the target.
    o_pairs = []
    for k in range(1, 9):
        e = by[f"O{k}"]
        a = e["spec"].target[0]
        assert e["spec"].target == (a, a) and e["pre"] is None
        tgt = [t for t in allowed(e) if satisfies(a, t)]
        assert len(tgt) == 1
        c, s = env.type_color(tgt[0]), env.type_shape(tgt[0])
        partner = (lambda t: env.type_shape(t) == s) if a.startswith("color=") else (lambda t: env.type_color(t) == c)
        assert any(partner(t) and not satisfies(a, t) for t in allowed(e))
        assert a.startswith("color=") == (k <= 4)
        o_pairs.append((c, s))
    assert len(set(o_pairs)) == 8
    # K and H: the same two-way confound and target, one for one; K has a phase 1 on every type
    k_pairs, kinds = [], []
    for k in range(1, 9):
        ke, he = by[f"K{k}"], by[f"H{k}"]
        assert ke["spec"].target == he["spec"].target and allowed(ke) == allowed(he) and he["pre"] is None
        assert ke["pre"].target == ke["spec"].target and ke["pre"].allowed_types is None
        a = ke["spec"].target[0]
        tgt = [t for t in allowed(ke) if satisfies(a, t)]
        assert len(tgt) == 1 and len(allowed(ke)) == 10
        c, s = env.type_color(tgt[0]), env.type_shape(tgt[0])
        assert all((env.type_color(t) == c) == (env.type_shape(t) == s) for t in allowed(ke))
        k_pairs.append((c, s))
        kinds.append(a.split("=")[0])
    assert len(set(k_pairs)) == 8 and kinds.count("color") == 4
    # P: an attribute confined to a region, half colors
    p = [by[f"P{k}"]["spec"] for k in range(1, 5)]
    assert all(sp.target_region in env.REGIONS for sp in p)
    assert sum(sp.target[0].startswith("color=") for sp in p) == 2


def test_h7_is_reproducible_and_seed_dependent():
    a = E020.suite(b"\x01" * 32)
    b = E020.suite(b"\x01" * 32)
    c = E020.suite(b"\x02" * 32)
    assert [e["spec"].to_dict() for e in a] == [e["spec"].to_dict() for e in b]
    assert [e["spec"].to_dict() for e in a] != [e["spec"].to_dict() for e in c]


def test_the_reading_code_matches_the_level1_freeze():
    assert E020.drift() == []
