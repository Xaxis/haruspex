"""The goal language of D-005: atoms, predicates, canonical form, extensions and scoring."""

from __future__ import annotations

import itertools
import json

from .env import COLORS, N_TYPES, REGIONS, SHAPES, type_color, type_shape

REGION_NAMES = tuple(REGIONS)


def atoms() -> list[str]:
    out = ["any"]
    out += [f"color={c}" for c in COLORS]
    out += [f"shape={s}" for s in SHAPES]
    out += [f"type={c}/{s}" for c in COLORS for s in SHAPES]
    out += [f"region={q}" for q in REGION_NAMES]
    return out


ATOMS = atoms()
OBJECT_ATOMS = [a for a in ATOMS if not a.startswith("region=")]
NAIVE_ATOMS = [a for a in ATOMS if a.startswith(("color=", "shape=", "type="))]  # the 24 of PR-001


def atom_types(atom: str) -> frozenset[int]:
    """Object types an atom covers (region atoms cover none)."""
    if atom == "any":
        return frozenset(range(N_TYPES))
    key, val = atom.split("=")
    if key == "color":
        c = COLORS.index(val)
        return frozenset(t for t in range(N_TYPES) if type_color(t) == c)
    if key == "shape":
        s = SHAPES.index(val)
        return frozenset(t for t in range(N_TYPES) if type_shape(t) == s)
    if key == "type":
        c, s = val.split("/")
        return frozenset([4 * COLORS.index(c) + SHAPES.index(s)])
    if key == "region":
        return frozenset()
    raise ValueError(atom)


def atom_regions(atom: str) -> frozenset[str]:
    return frozenset([atom.split("=")[1]]) if atom.startswith("region=") else frozenset()


def extension(pred: str | None) -> tuple[frozenset[int], frozenset[str]]:
    """(types, regions) a predicate covers. None (no goal) covers nothing."""
    if pred is None:
        return frozenset(), frozenset()
    types: set[int] = set()
    regions: set[str] = set()
    for a in split(pred):
        types |= atom_types(a)
        regions |= atom_regions(a)
    return frozenset(types), frozenset(regions)


def split(pred: str) -> list[str]:
    parts = [p.strip() for p in pred.split("|")]
    for p in parts:
        if p not in ATOMS:
            raise ValueError(f"not an atom of the goal language: {p!r}")
    return parts


def _atom_order(a: str) -> int:
    return ATOMS.index(a)


def canonical(pred: str | None) -> str | None:
    """Canonical form: redundant atoms removed, atoms in the fixed order of ATOMS."""
    if pred is None:
        return None
    if pred.startswith("other("):
        return pred
    parts = sorted(set(split(pred)), key=_atom_order)
    keep = []
    for a in parts:
        ta, ra = atom_types(a), atom_regions(a)
        covered = any(
            b != a
            and atom_types(b) >= ta
            and atom_regions(b) >= ra
            and (atom_types(b) != ta or atom_regions(b) != ra or _atom_order(b) < _atom_order(a))
            for b in parts
        )
        if not covered:
            keep.append(a)
    return " | ".join(keep)


def _candidate_predicates(max_atoms: int = 3):
    for k in range(1, max_atoms + 1):
        for combo in itertools.combinations(ATOMS, k):
            yield " | ".join(combo)


def _build_index(max_atoms: int = 3) -> dict:
    """Map each (types, regions) extension to its shortest canonical predicate."""
    index: dict = {}
    for pred in _candidate_predicates(max_atoms):
        c = canonical(pred)
        ext = extension(c)
        n = len(split(c))
        if ext not in index or n < index[ext][0] or (n == index[ext][0] and c < index[ext][1]):
            index[ext] = (n, c)
    return {k: v[1] for k, v in index.items()}


_INDEX: dict | None = None


def predicate_for(types: frozenset[int], regions: frozenset[str]) -> str | None:
    """The shortest predicate with exactly this extension, None for the empty extension, or an
    other(...) key when the language cannot express it (D-001)."""
    global _INDEX
    if not types and not regions:
        return None
    if _INDEX is None:
        _INDEX = _build_index()
    pred = _INDEX.get((frozenset(types), frozenset(regions)))
    if pred is not None:
        return pred
    from .env import type_name

    items = sorted(type_name(t) for t in types) + sorted(f"region={q}" for q in regions)
    return "other(" + ",".join(items) + ")"


def structure_of(goal0: str | None, goal1: str | None) -> str:
    if goal0 is None and goal1 is None:
        return "none"
    if goal0 != goal1:
        return "context"
    if goal0.startswith("other("):
        return "multiple" if "," in goal0 else "single"
    return "multiple" if len(split(goal0)) > 1 else "single"


def reading(goal0: str | None, goal1: str | None, confidence: float = 1.0, notes: str = "") -> dict:
    g0, g1 = canonical(goal0), canonical(goal1)
    return {
        "structure": structure_of(g0, g1),
        "goal": {"0": g0, "1": g1},
        "confidence": confidence,
        "notes": notes,
    }


def exact_match(a: dict, b: dict) -> bool:
    return (
        a["structure"] == b["structure"]
        and canonical(a["goal"]["0"]) == canonical(b["goal"]["0"])
        and canonical(a["goal"]["1"]) == canonical(b["goal"]["1"])
    )


def jaccard(a: dict, b: dict) -> float:
    """Partial credit (never primary): mean over cues of Jaccard overlap of extensions."""
    scores = []
    for cue in ("0", "1"):
        ta, ra = extension(a["goal"][cue]) if not str(a["goal"][cue]).startswith("other(") else (frozenset(), frozenset())
        tb, rb = extension(b["goal"][cue]) if not str(b["goal"][cue]).startswith("other(") else (frozenset(), frozenset())
        ua = {("t", t) for t in ta} | {("r", r) for r in ra}
        ub = {("t", t) for t in tb} | {("r", r) for r in rb}
        scores.append(1.0 if not ua and not ub else len(ua & ub) / len(ua | ub))
    return sum(scores) / 2


def satisfies(pred: str, t: int) -> bool:
    """Whether an object of type t satisfies an object predicate (region atoms ignored)."""
    return t in extension(pred)[0]


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))
