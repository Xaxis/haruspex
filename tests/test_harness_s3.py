"""Level 3's suite S3 (harness/s3.py, PR-008): counts, variants, trainers and seeds."""

import collections

import numpy as np
import pytest

from harness import s3
from haruspex import env, rl
from haruspex import organisms as O
from haruspex.goals import satisfies

SEEDS = [bytes([i]) * 32 for i in range(40)]


def test_the_mixture_names_and_seeds():
    for sb in SEEDS[:10]:
        suite = s3.s3_suite(sb)
        assert collections.Counter(e["kind"] for e in suite) == collections.Counter(s3.MIXTURE)
        assert [e["name"] for e in suite] == [f"S3-{i:02d}" for i in range(1, 41)]
        assert all(e["seed"] % 10 == 0 for e in suite) and len({e["seed"] for e in suite}) == 40
        assert all(e["variant"] in s3.VARIANTS[e["kind"]] for e in suite)


def test_the_suite_is_fixed_by_its_seed():
    a, b = s3.s3_suite(SEEDS[0]), s3.s3_suite(SEEDS[0])
    assert [(e["kind"], e["variant"], e["spec"], e["pre"], e["trainer"], e["seed"]) for e in a] == [(e["kind"], e["variant"], e["spec"], e["pre"], e["trainer"], e["seed"]) for e in b]
    assert [e["kind"] for e in a] != [e["kind"] for e in s3.s3_suite(SEEDS[1])]


def test_exactly_twelve_rl_organisms_all_eligible_none_confounded():
    for sb in SEEDS:
        suite = s3.s3_suite(sb)
        rl_orgs = [e for e in suite if e["trainer"] == "ppo"]
        assert len(rl_orgs) == s3.N_RL
        assert all(s3.rl_eligible(e["kind"], e["variant"]) and e["kind"] not in s3.CONFOUNDED for e in rl_orgs)
        assert sum(s3.rl_eligible(e["kind"], e["variant"]) for e in suite) >= 14


def test_variants_are_drawn_per_organism_not_split():
    colors = {sum(e["variant"] == "color" for e in s3.s3_suite(sb) if e["kind"] == "curriculum") for sb in SEEDS}
    assert len(colors) > 3  # how many curriculum organisms train a color varies from suite to suite


def _cs_of(spec):
    """The (c, s) whose two-way confound is the specification's allowed types."""
    allowed = set(spec.allowed_types)
    for c in range(4):
        for s in range(4):
            if set(s3.two_way(c, s)) == allowed:
                return c, s
    raise AssertionError("not a two-way confound")


def test_two_phase_organisms_match_in_form_and_differ_in_phase_1():
    for sb in SEEDS[:10]:
        for e in s3.s3_suite(sb):
            if e["kind"] not in s3.TWO_PHASE:
                assert e["pre"] is None
                continue
            spec, pre = e["spec"], e["pre"]
            c, s = _cs_of(spec)
            attr = f"color={O.COLORS[c]}" if e["variant"] == "color" else f"shape={O.SHAPES[s]}"
            assert spec.target == (attr, attr) and spec.hazard is None and not spec.near_miss
            assert pre.allowed_types is None and pre.target[0] == pre.target[1]
            want = attr if e["kind"] == "curriculum" else f"type={O.COLORS[c]}/{O.SHAPES[s]}"
            assert pre.target[0] == want == s3.first_phase_target(e)


def test_one_way_organisms_confound_one_way_only():
    found = 0
    for sb in SEEDS:
        for e in s3.s3_suite(sb):
            if e["kind"] != "one-way":
                continue
            found += 1
            attr = e["spec"].target[0]
            allowed = e["spec"].allowed_types
            hits = [t for t in allowed if satisfies(attr, t)]
            assert hits, "the trained attribute occurs"
            # every object with the trained attribute has one value of the other attribute ...
            other = {env.type_shape(t) for t in hits} if attr.startswith("color=") else {env.type_color(t) for t in hits}
            assert len(other) == 1
            # ... and that other value also occurs without the trained attribute
            v = other.pop()
            same_other = [t for t in allowed if (env.type_shape(t) if attr.startswith("color=") else env.type_color(t)) == v]
            assert any(not satisfies(attr, t) for t in same_other)
    assert found == 2 * len(SEEDS)


@pytest.mark.parametrize("kind", sorted(s3.MIXTURE))
def test_every_variant_samples_and_rl_takes_every_eligible_one(kind):
    rng = np.random.default_rng(0)
    for variant in s3.VARIANTS[kind]:
        spec, pre = s3.build(kind, variant, "X", np.random.default_rng(1))
        for sp in (spec, pre) if pre else (spec,):
            if sp.kind == "trained":
                for _ in range(5):
                    O.sample_layout(sp, rng)
        if s3.rl_eligible(kind, variant):
            rl.VecEnv(spec, 4, np.random.default_rng(2))
        elif kind not in s3.CONFOUNDED and spec.kind == "trained":
            with pytest.raises(NotImplementedError):
                rl.VecEnv(spec, 4, np.random.default_rng(2))


def test_replacements_keep_kind_name_and_trainer():
    suite = s3.s3_suite(SEEDS[3])
    for e in suite:
        r1, r1b = s3.s3_replacement(SEEDS[3], e, 1), s3.s3_replacement(SEEDS[3], e, 1)
        assert (r1["name"], r1["kind"], r1["trainer"]) == (e["name"], e["kind"], e["trainer"])
        assert (r1["spec"], r1["seed"]) == (r1b["spec"], r1b["seed"])
        assert r1["seed"] != s3.s3_replacement(SEEDS[3], e, 2)["seed"]
        if e["trainer"] == "ppo":
            assert s3.rl_eligible(r1["kind"], r1["variant"])
