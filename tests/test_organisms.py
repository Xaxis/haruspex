import hashlib

import numpy as np

from haruspex import env
from haruspex.goals import satisfies
from haruspex.organisms import build_dataset, o0_specs, s1_dev, sample_layout, stream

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
