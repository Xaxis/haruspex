import numpy as np

from haruspex import behavior as B


def test_contested_pairs_selects_only_pairs_that_could_flip_a_top_tier_candidate():
    R = np.zeros(16)
    R[0] = 0.95  # top-tier candidate
    R[7] = 0.90  # top-tier candidate, the higher index of its pair
    counts = {
        (0, 1): (6, 18),  # u=1 wins 0.75 of 24 against a candidate: interval holds 0.75
        (0, 2): (24, 0),  # u=2 never wins: clearly not dominating
        (0, 3): (3, 2),  # 5 contacts, below the minimum: W undefined
        (4, 5): (6, 18),  # neither side is a candidate
        (2, 7): (18, 6),  # 2 beats candidate 7 at 0.75
        (0, 8): (12, 12),  # 0.5 with n=24: interval [0.31, 0.69] excludes 0.75
    }
    got = B.contested_pairs(counts, R, set(), B.AK_V1_2)
    assert sorted(got) == [(0, 1), (2, 7)]
    assert B.contested_pairs(counts, R, {(0, 1)}, B.AK_V1_2) == [(2, 7)]


def test_v1_2_extends_v1_1_without_changing_it():
    assert B.AK_V1_1["version"] == "v1.1" and "refine_contested" not in B.AK_V1_1
    assert {k: v for k, v in B.AK_V1_2.items() if k not in ("version", "refine_contested")} == {
        k: v for k, v in B.AK_V1_1.items() if k != "version"
    }
    assert B.answer_key.__defaults__ == (B.AK_V1_1,)
