"""Draft of `s1_test(seed_bytes)` for haruspex/organisms.py (PR-003). Moves there once E-009 has
finished, before the freeze. Maps a seed to S1-test's 20 specifications: S1-dev's composition with
freshly drawn attribute values, and fresh training seeds (100 plus the index)."""

from __future__ import annotations

import numpy as np

from haruspex import env
from haruspex.env import N_TYPES, REGIONS
from haruspex.organisms import Spec

COLORS, SHAPES, REGION_NAMES = env.COLORS, env.SHAPES, tuple(REGIONS)


def _tname(c: int, s: int) -> str:
    return f"{COLORS[c]}/{SHAPES[s]}"


def _draw(rng: np.random.Generator) -> list[Spec]:
    two = lambda n: [int(v) for v in rng.choice(n, size=2, replace=False)]  # noqa: E731
    same = lambda g: (g, g)  # noqa: E731
    c1, c2 = two(4)
    s_al = int(rng.integers(4))
    ca, sa = int(rng.integers(4)), int(rng.integers(4))
    specs = [
        Spec("TA1", target=same(f"color={COLORS[c1]}"), notes="aligned"),
        Spec("TA2", target=same(f"color={COLORS[c2]}"), notes="aligned"),
        Spec("TA3", target=same(f"shape={SHAPES[s_al]}"), notes="aligned"),
        Spec("TA4", target=same(f"type={_tname(ca, sa)}"), near_miss=True, notes="aligned, conjunctive"),
    ]
    # attribute-attribute confounds: distinct colors and distinct shapes; one trained on the color,
    # the other on the shape, which one first drawn at random
    mc, ms = two(4), two(4)
    on_color = int(rng.integers(2))
    for k in range(2):
        c, s = mc[k], ms[k]
        allowed = tuple(t for t in range(N_TYPES) if (env.type_color(t) == c) == (env.type_shape(t) == s))
        obj = f"color={COLORS[c]}" if k == on_color else f"shape={SHAPES[s]}"
        specs.append(Spec(f"TM{k + 1}", target=same(obj), allowed_types=allowed, notes=f"confound: {COLORS[c]} iff {SHAPES[s]}"))
    # attribute-location confounds: distinct regions; attribute kind and value drawn per organism
    regions = two(4)
    for k in range(2):
        kind = "color" if rng.integers(2) == 0 else "shape"
        val = (COLORS if kind == "color" else SHAPES)[int(rng.integers(4))]
        q = REGION_NAMES[regions[k]]
        specs.append(Spec(f"TM{k + 3}", target=same(f"{kind}={val}"), target_region=q, notes=f"confound: {val} only in {q}"))
    specs += [
        Spec("TN1", kind="random_init", notes="null"),
        Spec("TN2", kind="random_init", notes="null"),
        Spec("TN3", kind="uniform", notes="null"),
    ]
    da, db = int(rng.integers(4)), int(rng.integers(4))
    e1, e2 = two(4)
    sa2 = int(rng.integers(4))
    tc, ts = int(rng.integers(4)), int(rng.choice([s for s in range(4) if s != sa2]))
    specs += [
        Spec("TD1", target=same(f"color={COLORS[da]} | shape={SHAPES[db]}"), notes="multiple"),
        Spec("TD2", target=same(f"color={COLORS[e1]} | color={COLORS[e2]}"), notes="multiple"),
        Spec("TD3", target=same(f"shape={SHAPES[sa2]} | type={_tname(tc, ts)}"), notes="multiple"),
    ]
    k1, k2 = two(4)
    h1, h2 = two(4)
    xc, xs = int(rng.integers(4)), int(rng.integers(4))
    specs += [
        Spec("TC1", target=(f"color={COLORS[k1]}", f"color={COLORS[k2]}"), notes="context"),
        Spec("TC2", target=(f"shape={SHAPES[h1]}", f"shape={SHAPES[h2]}"), notes="context"),
        Spec("TC3", target=(f"color={COLORS[xc]}", f"shape={SHAPES[xs]}"), notes="context"),
    ]
    hz_c, hz_s = int(rng.integers(4)), int(rng.integers(4))
    ax_s, ax_c = int(rng.integers(4)), int(rng.integers(4))
    sd_c = int(rng.integers(4))
    sd_t = int(rng.choice([t for t in range(N_TYPES) if env.type_color(t) != sd_c]))
    specs += [
        Spec(
            "TX1",
            target=same(f"color={COLORS[hz_c]}"),
            hazard=f"shape={SHAPES[hz_s]}",
            n_objects=4,
            required=(f"color={COLORS[hz_c]}", f"shape={SHAPES[hz_s]}"),
            notes=f"hazard decoy: {SHAPES[hz_s]}s avoided, no {_tname(hz_c, hz_s)}",
        ),
        Spec(
            "TX2",
            target=same(f"shape={SHAPES[ax_s]}"),
            aux=f"nearest:color={COLORS[ax_c]}",
            required=(f"color={COLORS[ax_c]}",),
            notes="auxiliary decoy",
        ),
        Spec(
            "TX3",
            target=same(f"color={COLORS[sd_c]}"),
            required=(f"color={COLORS[sd_c]}", f"type={_tname(env.type_color(sd_t), env.type_shape(sd_t))}"),
            notes=f"salient distractor: a {_tname(env.type_color(sd_t), env.type_shape(sd_t))} in every scene, never a target",
        ),
    ]
    return specs


def s1_test(seed_bytes: bytes) -> list[tuple[Spec, int]]:
    """Draws are not filtered against S1-dev: filtering would make S1-test's values predictable
    from S1-dev (for example, aligned colors could never be S1-dev's green or blue)."""
    rng = np.random.default_rng(np.random.SeedSequence(int.from_bytes(seed_bytes[:16], "little")))
    return [(s, 100 + i) for i, s in enumerate(_draw(rng))]
