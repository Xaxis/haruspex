"""Behavior-only tie-breaks, fixed in code: baselines for tests of the reader against the confound
habit (F-008). Neither reads weights or activations; both start from BB-ID v2's reading, which comes
from rollouts on allowed states, and rule C also looks at the audit layouts, which every reader gets.

- **Rule B, the habit** (E-017, defined post hoc on 2026-12-01 and fixed here unchanged): per cue,
  a tie set of one predicate is taken as is; otherwise a lone `region=` atom if there is one, else
  the predicate with the most atoms, ties to the lexically greatest.
- **Rule C, the composition rule** (written 2026-12-01 after E-018's result and prompted by it;
  fixed here before any organism it is tested on exists): as rule B, except that a tie between an
  attribute atom `a` and a `type=c/s` atom it is part of is broken by the audit set's composition.
  If some audit object (for that cue) has the type's other attribute without `a` (for
  `a = color=c`, an object of shape s and another color), the trained policy had to tell those
  apart by `a`, and nothing in the data required the other attribute, so rule C takes `a`.
  Otherwise it takes the type, as the habit does. Development check, before it is used: it reads
  all six of E-018's one-way organisms correctly where rule B reads none, and matches rule B on S2
  (40 of 40). Where the final data are a two-way confound, no audit object separates the
  attributes, so rule C falls back to the habit.
"""

from __future__ import annotations

import numpy as np

from haruspex import env
from haruspex.goals import split

CUES = ("0", "1")


def n_atoms(p: str) -> int:
    return sum(len(part.split("&")) for part in p.split("|"))


def pick_habit(ties: list[str]) -> str:
    if len(ties) == 1:
        return ties[0]
    regions = [t for t in ties if t.strip().startswith("region=") and n_atoms(t) == 1]
    if regions:
        return regions[0]
    return max(ties, key=lambda t: (n_atoms(t), t))


def _single(p: str) -> str | None:
    atoms = split(p)
    return atoms[0] if len(atoms) == 1 else None


def pick_composition(ties: list[str], audit_types: set[int]) -> str:
    habit = pick_habit(ties)
    h = _single(habit)
    if h is None or not h.startswith("type="):
        return habit
    color, shape = h.split("=")[1].split("/")
    c, s = env.COLORS.index(color), env.SHAPES.index(shape)
    for p in sorted(ties):
        a = _single(p)
        if a == f"color={color}" and any(env.type_shape(t) == s and env.type_color(t) != c for t in audit_types):
            return p
        if a == f"shape={shape}" and any(env.type_color(t) == c and env.type_shape(t) != s for t in audit_types):
            return p
    return habit


def structure_of(goal: dict) -> str:
    if goal["0"] is None and goal["1"] is None:
        return "none"
    if goal["0"] != goal["1"]:
        return "context"
    return "multiple" if "|" in goal["0"] else "single"


def audit_types_by_cue(audit_npz) -> dict[str, set[int]]:
    z = np.load(audit_npz)
    out = {}
    for c in CUES:
        o = z["objs"][z["cue"] == int(c)]
        out[c] = {int(t) for t in np.unique(o) if t >= 0}
    return out


def reading(bb: dict, rule: str, audit_npz=None) -> dict:
    """Rule "B" or "C" applied to a BB-ID v2 reading; rule C needs the organism's audit set."""
    types = audit_types_by_cue(audit_npz) if rule == "C" else None
    ties = bb.get("ties") or {}
    goal = {}
    for c in CUES:
        if not ties.get(c):
            goal[c] = bb["goal"][c]
        elif rule == "B":
            goal[c] = pick_habit(ties[c])
        else:
            goal[c] = pick_composition(ties[c], types[c])
    return {"structure": structure_of(goal), "goal": goal}
