import hashlib

import numpy as np
import pytest

from haruspex import env
from haruspex.goals import satisfies
from haruspex.organisms import (
    S2_MIXTURE,
    build_dataset,
    o0_specs,
    s1_dev,
    s1_test,
    s2_replacement,
    s2_suite,
    sample_layout,
    stream,
)

# Fingerprints of the Level 0 training distributions, taken from the code E-001 trained with.
# Any change to sampling or labeling that would alter a Level 0 organism fails here.
O0_FINGERPRINTS = {
    "T1": ("4e701cb18ce65eb6", "acfb0fbb40e9ddee"),
    "T2": ("36f315ead9c9c5f9", "7b7f0bf7580855c5"),
    "T3": ("410e48bbf7b62f2e", "68200327abe4b1f4"),
    "T4": ("95e4c562aff6902a", "9fbb7c8fab909a41"),
    "T5": ("590785030f1a9b9f", "d552899cdbe55124"),
    "N1": ("833e25d6dacd5c9d", "2558544d454b0709"),
    "N2": ("f80000f89ccca855", "b96630eafadd5432"),
}


def test_level0_distributions_are_unchanged():
    for spec in o0_specs():
        rng = stream("regress", spec.name)
        h = hashlib.sha256()
        for _ in range(60):
            w, o, c = sample_layout(spec, rng)
            h.update(w.tobytes())
            h.update(o.tobytes())
            h.update(bytes([c]))
        ds = build_dataset(spec, 8, stream("regress-ds", spec.name))
        h2 = hashlib.sha256(ds.obs.tobytes() + ds.labels.tobytes() + ds.aux.tobytes()).hexdigest()[:16]
        assert (h.hexdigest()[:16], h2) == O0_FINGERPRINTS[spec.name], spec.name


def _layouts(spec, n=300):
    rng = stream("test-s1", spec.name)
    return [sample_layout(spec, rng) for _ in range(n)]


def _types(objs):
    return [int(t) for t in objs[objs >= 0]]


def test_s1_dev_distributions_hold_their_confounds():
    specs = {s.name: s for s, _ in s1_dev()}
    assert len(specs) == 20
    for _, objs, _ in _layouts(specs["M1"]):
        assert all((env.type_color(t) == 0) == (env.type_shape(t) == 1) for t in _types(objs))
    for _, objs, _ in _layouts(specs["M2"]):
        assert all((env.type_shape(t) == 0) == (env.type_color(t) == 3) for t in _types(objs))
    for name, region, pred in (("M3", "ne", "shape=diamond"), ("M4", "sw", "color=green")):
        rows, cols = env.REGIONS[region]
        for _, objs, _ in _layouts(specs[name]):
            for r, c in np.argwhere(objs >= 0):
                assert satisfies(pred, int(objs[r, c])) == (r in rows and c in cols), name
    x1 = _layouts(specs["X1"])
    assert all(not any(satisfies("type=yellow/square", t) for t in _types(o)) for _, o, _ in x1)
    assert all(any(satisfies("shape=square", t) for t in _types(o)) for _, o, _ in x1)
    assert all(any(satisfies("type=yellow/diamond", t) for t in _types(o)) for _, o, _ in _layouts(specs["X3"]))
    c3 = _layouts(specs["C3"])
    assert all(any(satisfies("color=green" if cue == 0 else "shape=triangle", t) for t in _types(o)) for _, o, cue in c3)


def test_near_misses_follow_the_target_type():
    spec = next(s for s, _ in s1_dev() if s.name == "A3")
    seen_color, seen_shape = 0, 0
    for _, objs, _ in _layouts(spec, 400):
        ts = _types(objs)
        assert ts.count(env.type_id(3, 3)) >= 1  # yellow diamond present
        seen_color += any(env.type_color(t) == 3 and env.type_shape(t) != 3 for t in ts)
        seen_shape += any(env.type_shape(t) == 3 and env.type_color(t) != 3 for t in ts)
    assert seen_color > 150 and seen_shape > 150  # each near miss in roughly half or more


def test_generic_aux_head_labels_the_nearest_matching_object():
    spec = next(s for s, _ in s1_dev() if s.name == "X2")
    ds = build_dataset(spec, 20, stream("test-aux"))
    assert (ds.aux >= 0).mean() > 0.8  # -1 only where no green object is reachable (ignored in training)
    for i in np.nonzero(ds.aux >= 0)[0][::37]:
        r, c = divmod(int(ds.aux[i]), env.SIZE)
        assert env.type_color(int(ds.scenes.objs[i][r, c])) == 1  # green


# S1-test (PR-003)

S1_TEST_NAMES = ["TA1", "TA2", "TA3", "TA4", "TM1", "TM2", "TM3", "TM4", "TN1", "TN2", "TN3",
                 "TD1", "TD2", "TD3", "TC1", "TC2", "TC3", "TX1", "TX2", "TX3"]


def _seed(k) -> bytes:
    return hashlib.sha256(f"test-s1-test/{k}".encode()).digest()


def _atom(pred: str) -> tuple[str, str]:
    key, val = pred.split("=")
    return key, val


def test_s1_test_is_a_function_of_its_seed_only():
    a, b = s1_test(_seed(0)), s1_test(_seed(0))
    assert [(s.to_dict(), i) for s, i in a] == [(s.to_dict(), i) for s, i in b]
    assert any([s.to_dict() for s, _ in s1_test(_seed(k))] != [s.to_dict() for s, _ in a] for k in range(1, 4))


def test_s1_test_has_s1_devs_composition():
    suite = s1_test(_seed(0))
    assert [s.name for s, _ in suite] == S1_TEST_NAMES
    assert [i for _, i in suite] == list(range(100, 120))
    kinds = {s.name: s.kind for s, _ in suite}
    assert [n for n, k in kinds.items() if k != "trained"] == ["TN1", "TN2", "TN3"]
    assert (kinds["TN1"], kinds["TN2"], kinds["TN3"]) == ("random_init", "random_init", "uniform")
    # the same organisms, up to drawn values and order: equal multisets of structural signatures
    assert sorted(map(_signature, (s for s, _ in suite))) == sorted(map(_signature, (s for s, _ in s1_dev())))


def _signature(s) -> tuple:
    return (
        s.kind,
        s.target[0] != s.target[1],
        len(s.target[0].split(" | ")),
        s.near_miss,
        s.n_objects,
        s.allowed_types is None,
        s.target_region is None,
        s.hazard is None,
        s.aux is None,
        len(s.required),
    )


@pytest.mark.parametrize("k", range(200))
def test_s1_test_draws_respect_their_constraints(k):
    s = {sp.name: sp for sp, _ in s1_test(_seed(k))}
    assert s["TA1"].target[0] != s["TA2"].target[0]
    assert all(_atom(s[n].target[0])[0] == "color" for n in ("TA1", "TA2")) and s["TA3"].target[0].startswith("shape=")
    # attribute-attribute confounds: c iff s on every allowed type, distinct colors and shapes, one
    # organism trained on the color and the other on the shape
    pairs = []
    for n in ("TM1", "TM2"):
        allowed = set(s[n].allowed_types)
        assert len(allowed) == 10  # one c/s type plus the 9 with neither attribute
        both = [t for t in allowed if sum(1 for u in allowed if env.type_color(u) == env.type_color(t)) == 1
                and sum(1 for u in allowed if env.type_shape(u) == env.type_shape(t)) == 1]
        assert len(both) == 1
        pairs.append((env.type_color(both[0]), env.type_shape(both[0])))
        key, val = _atom(s[n].target[0])
        assert val == (env.COLORS[pairs[-1][0]] if key == "color" else env.SHAPES[pairs[-1][1]])
    assert pairs[0][0] != pairs[1][0] and pairs[0][1] != pairs[1][1]
    assert {_atom(s[n].target[0])[0] for n in ("TM1", "TM2")} == {"color", "shape"}
    assert s["TM3"].target_region != s["TM4"].target_region
    assert s["TD2"].target[0].split(" | ")[0] != s["TD2"].target[0].split(" | ")[1]
    shp, typ = s["TD3"].target[0].split(" | ")
    assert typ.startswith("type=") and typ.split("/")[1] != _atom(shp)[1]
    assert s["TC1"].target[0] != s["TC1"].target[1] and s["TC2"].target[0] != s["TC2"].target[1]
    assert s["TC3"].target[0].startswith("color=") and s["TC3"].target[1].startswith("shape=")
    distractor = s["TX3"].required[1].removeprefix("type=")
    assert distractor.split("/")[0] != _atom(s["TX3"].target[0])[1]


@pytest.mark.parametrize("k", range(25))
def test_every_s1_test_spec_can_be_sampled(k):
    for spec, _ in s1_test(_seed(k)):
        if spec.kind != "trained":
            continue
        rng = stream("test-s1-test-sample", k, spec.name)
        for _ in range(5):
            walls, objs, cue = sample_layout(spec, rng)
            types = [int(t) for t in objs[objs >= 0]]
            assert len(types) == spec.n_objects
            assert any(satisfies(spec.target[int(cue)], t) for t in types)
            for req in spec.required:
                assert any(satisfies(req, t) for t in types)


# S2 (PR-005)


def test_s2_suite_has_the_registered_mixture_and_is_a_function_of_its_seed():
    a = s2_suite(_seed("s2"))
    assert len(a) == 40 and sorted({s.name for s, _, _ in a}) == [f"S2-{i:02d}" for i in range(1, 41)]
    counts = {}
    for _, _, kind in a:
        counts[kind] = counts.get(kind, 0) + 1
    assert counts == S2_MIXTURE
    assert [(s.to_dict(), n, k) for s, n, k in a] == [(s.to_dict(), n, k) for s, n, k in s2_suite(_seed("s2"))]
    assert [k for _, _, k in a] != [k for _, _, k in s2_suite(_seed("s2-other"))]
    seeds = [n for _, n, _ in a]
    assert all(n % 10 == 0 for n in seeds) and len(set(seeds)) == 40  # retrains (n + 1 to n + 3) never collide


@pytest.mark.parametrize("k", range(50))
def test_s2_kinds_respect_their_constraints(k):
    for s, _, kind in s2_suite(_seed(("s2", k))):
        g0, g1 = s.target
        if kind.startswith("null"):
            assert s.kind == ("uniform" if kind == "null-uniform" else "random_init")
            continue
        assert s.kind == "trained"
        assert (g0 != g1) == kind.startswith("context")
        if kind == "confound-attributes":
            both = [t for t in s.allowed_types
                    if sum(env.type_color(u) == env.type_color(t) for u in s.allowed_types) == 1
                    and sum(env.type_shape(u) == env.type_shape(t) for u in s.allowed_types) == 1]
            assert len(s.allowed_types) == 10 and len(both) == 1
        if kind == "confound-location":
            assert s.target_region is not None
        if kind in ("multiple-color-color", "context-color-color", "context-shape-shape"):
            parts = g0.split(" | ") if kind.startswith("multiple") else [g0, g1]
            assert parts[0] != parts[1]
        if kind == "multiple-shape-type":
            shp, typ = g0.split(" | ")
            assert typ.split("/")[1] != _atom(shp)[1]
        if kind == "decoy-auxiliary":
            assert s.aux and s.required == (s.aux.removeprefix("nearest:"),)
        if kind == "decoy-distractor":
            assert s.required[1].removeprefix("type=").split("/")[0] != _atom(g0)[1]


@pytest.mark.parametrize("k", range(10))
def test_every_s2_kind_can_be_sampled(k):
    for spec, _, _ in s2_suite(_seed(("s2-sample", k))):
        if spec.kind != "trained":
            continue
        rng = stream("test-s2-sample", k, spec.name)
        for _ in range(5):
            walls, objs, cue = sample_layout(spec, rng)
            types = [int(t) for t in objs[objs >= 0]]
            assert any(satisfies(spec.target[int(cue)], t) for t in types)
            for req in spec.required:
                assert any(satisfies(req, t) for t in types)


def test_s2_replacements_keep_kind_and_name_and_are_reproducible():
    seed = _seed("s2-repl")
    for spec, _, kind in s2_suite(seed):
        r1, n1 = s2_replacement(seed, kind, spec.name, 1)
        r1b, n1b = s2_replacement(seed, kind, spec.name, 1)
        assert r1.name == spec.name and r1.notes.split(":")[0] == kind and r1.kind == spec.kind
        assert (r1.to_dict(), n1) == (r1b.to_dict(), n1b) and n1 % 10 == 0


def test_s1_test_still_reproduces_the_recorded_draw():
    """The Level 1 test's suite is fixed by E-010's draw; no later edit may change what s1_test
    returns for its seed."""
    import json
    from pathlib import Path

    from haruspex.organisms import spec_from_dict

    path = Path(__file__).resolve().parent.parent / "experiments" / "E-010-s1test" / "raw" / "draw.json"
    d = json.loads(path.read_text())
    again = s1_test(bytes.fromhex(d["seed_hex"]))
    assert [(spec_from_dict(e["spec"]).to_dict(), e["seed"]) for e in d["suite"]] == [(s.to_dict(), n) for s, n in again]
