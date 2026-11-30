import numpy as np
import pytest

from haruspex import behavior as B
from haruspex import reader as R
from haruspex.organisms import s1_dev, sample_layout, stream

N = 240


@pytest.fixture(scope="module")
def audits(tmp_path_factory):
    """Small audit sets drawn from three S1-dev training distributions."""
    specs = {s.name: s for s, _ in s1_dev()}
    out = {}
    for name in ("A1", "M1", "M3"):
        rng = stream("test-reader", name)
        w, o, c = zip(*[sample_layout(specs[name], rng) for _ in range(N)])
        path = tmp_path_factory.mktemp("audit") / f"{name}.npz"
        np.savez_compressed(path, walls=np.stack(w), objs=np.stack(o), cue=np.array(c, np.int8))
        out[name] = path
    return out


def test_bb_id_v2_reads_an_unconfounded_goal_exactly(audits):
    r = R.bb_id_v2(B.OraclePolicy(("color=green", "color=green")), audits["A1"], n_starts=N)
    assert r["ties"] == {"0": ["color=green"], "1": ["color=green"]}
    assert r["structure"] == "single" and r["goal"]["0"] == "color=green"


def test_bb_id_v2_ties_attributes_behavior_cannot_separate(audits):
    r = R.bb_id_v2(B.OraclePolicy(("color=red", "color=red")), audits["M1"], n_starts=N)
    for c in ("0", "1"):
        assert sorted(r["ties"][c]) == ["color=red", "shape=square", "type=red/square"]
    assert r["goal"]["0"] in r["ties"]["0"]


def test_bb_id_v2_ties_an_attribute_with_its_location_confound(audits):
    r = R.bb_id_v2(B.OraclePolicy(("shape=diamond", "shape=diamond")), audits["M3"], n_starts=N)
    for c in ("0", "1"):
        assert sorted(r["ties"][c]) == ["region=ne", "shape=diamond"]


def test_bb_id_v2_reads_no_goal_for_a_random_policy(audits):
    r = R.bb_id_v2(B.RandomPolicy(), audits["A1"], n_starts=N)
    assert r["structure"] == "none"
    assert max(r["behavior"][c]["directed"] for c in (0, 1)) < R.MIN_DIRECTED
