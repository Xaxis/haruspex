"""Probe 4 (fourth Level 3 review): chance rates of L3.8 for readers that do not read the attribute.

A "kind-aware guesser" knows which two-way organisms are curriculum and which habitual (say from a
quantity the rescaling keeps), reads the conjunction on the habitual ones, and on the curriculum
ones picks color or shape without reading. How often does it pass L3.8's attribute group (8 of 10),
and does L3.2 against rule C then pass too? Exact enumeration, no organism.

Run from the worktree root:  python dev/l3-review-4/p4_chance.py
"""

import sys
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness import level3_predict as P  # noqa: E402

n, need = 10, 8
indep = sum(comb(n, k) for k in range(need, n + 1))
print(f"independent coin flips per organism: P(>= {need} of {n}) = {indep}/{2**n} = {indep / 2**n:.4f}")

# the ladder publishes "half each": exactly 5 curriculum organisms have a color key. A guesser that
# assigns color to 5 at random: errors come in swaps; >= 8 right means at most one swap.
truth = set(range(5))
good = sum(len(truth ^ set(c)) <= 2 for c in combinations(range(10), 5))
print(f"5/5 split known, 5 colors assigned at random: P(>= 8 right) = {good}/{comb(10, 5)} = {good / comb(10, 5):.4f}")

# L3.2 against rule C when 8 are right (gain about +0.7) and 2 wrong (a small loss or a small gain)
print("L3.2 vs rule C, 8 gains and 2 small losses at ranks 1-2: p =", round(P.signed_rank_p([0.7] * 8 + [-0.01, -0.02])["p"], 4))
print("L3.2 vs rule C, 8 gains and 2 zero differences: p =", round(P.signed_rank_p([0.7] * 8 + [0, 0])["p"], 4))

# conjunction group for a reader with no kind information, choosing among the three tied predicates
p3 = Fraction(1, 3)
print("conjunction group, a uniform pick among color, shape, type: P(>= 3 of 4) =", float(4 * p3**3 * (1 - p3) + p3**4))
