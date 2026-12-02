"""Level 3's suite S3 (harness/s3.py, PR-008): counts, variants, trainers and seeds."""

import collections
import json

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


def test_training_seeds_are_drawn_from_a_range_no_search_covers():
    seeds = [e["seed"] for sb in SEEDS for e in s3.s3_suite(sb)]
    assert all(s % 10 == 0 and 10 <= s <= 10 * s3.SEED_RANGE for s in seeds)
    assert sum(s > 2**40 for s in seeds) >= len(seeds) - 1  # 2^59 values, not a million
    assert len(set(seeds)) == len(seeds)


def _record(e, retrain=0):
    plain = json.loads(json.dumps(e["spec"].to_dict()))
    return {"name": e["name"], "member": f"{e['name']}-s{e['seed'] + retrain}", "kind": e["kind"], "variant": e["variant"], "trainer": e["trainer"], "spec": plain}


def test_a_revealed_mapping_must_be_the_suites_own_draw():
    sb = SEEDS[5]
    suite = s3.s3_suite(sb)
    mapping = {f"{i:08x}": _record(e, i % 4) for i, e in enumerate(suite)}
    replaced = s3.s3_replacement(sb, suite[7], 2)
    mapping["00000007"] = _record(replaced, 3)  # a second replacement's last retrain
    assert s3.check_mapping(sb, mapping) == []
    e = suite[0]
    other = next(k for k in s3.MIXTURE if k != e["kind"])
    bad = {
        "kind": {**mapping["00000000"], "kind": other},
        "spec": {**mapping["00000000"], "spec": {**mapping["00000000"]["spec"], "target": ["color=red", "color=red"]}},
        "member": {**mapping["00000000"], "member": f"{e['name']}-s{e['seed'] + 4}"},  # beyond the retrains
        "name": {**mapping["00000000"], "name": "S3-99"},
    }
    for label, rec in bad.items():
        assert s3.check_mapping(sb, {**mapping, "00000000": rec}) == ["00000000"], label
    assert s3.check_mapping(SEEDS[6], mapping) != []  # another seed's suite


def _attempts(seed, suite, passing_at):
    """Attempt records per name: the first passes at rule position passing_at[name], or all fail."""
    out = {}
    for name, e in suite.items():
        rule = [(f"{name}-s{d['seed'] + r}", k) for k, d in enumerate(s3._draws(seed, e)) for r in range(s3.MAX_RETRAINS + 1)]
        n = passing_at.get(name)
        rows = rule if n is None else rule[: n + 1]
        out[name] = [{"organism": o, "replacement": k, "passes": n is not None and i == n} for i, (o, k) in enumerate(rows)]
    return out


def _mapping_for(seed, suite, attempts):
    out = {}
    for i, (name, rows) in enumerate(sorted(attempts.items())):
        if rows[-1]["passes"]:
            d = s3._draws(seed, suite[name])[rows[-1]["replacement"]]
            out[f"id{i:02d}"] = {"name": name, "member": rows[-1]["organism"], "kind": d["kind"], "variant": d["variant"], "trainer": d["trainer"], "spec": d["spec"].to_dict()}
    return out


def test_check_attempts_holds_the_planter_to_the_rule():
    seed = bytes(range(32))
    suite = {e["name"]: e for e in s3.s3_suite(seed)}
    names = sorted(suite)
    passing = {n: 0 for n in names[2:]} | {names[1]: 5}  # names[0] dropped; names[1] passed on its second draw
    att = _attempts(seed, suite, passing)
    mapping = _mapping_for(seed, suite, att)
    assert not s3.check_mapping(seed, mapping) and not s3.check_attempts(seed, mapping, att)
    late = {**att, names[2]: att[names[2]] + [{**att[names[2]][0], "organism": f"{names[2]}-s{suite[names[2]]['seed'] + 1}"}]}
    assert any(names[2] in p for p in s3.check_attempts(seed, mapping, late))  # kept going after a pass
    skipped = {**att, names[1]: att[names[1]][1:]}
    assert any(names[1] in p for p in s3.check_attempts(seed, mapping, skipped))  # an attempt left out
    early = {**att, names[0]: att[names[0]][:4]}
    assert any(names[0] in p for p in s3.check_attempts(seed, mapping, early))  # dropped after one draw
    other = dict(mapping)
    aid = next(a for a, m in other.items() if m["name"] == names[1])
    other[aid] = {**other[aid], "member": att[names[1]][0]["organism"], **{k: suite[names[1]][k] for k in ("kind", "variant", "trainer")}, "spec": suite[names[1]]["spec"].to_dict()}
    assert not s3.check_mapping(seed, other)  # a draw of the suite, so check_mapping alone accepts it
    assert any(names[1] in p for p in s3.check_attempts(seed, other, att))  # but it failed, and the rule says so
    twice = {**mapping, "zz": mapping[aid]}
    assert set(s3.check_mapping(seed, twice)) >= {aid, "zz"}  # one name, two ids
    assert s3.check_attempts(seed, mapping, {n: r for n, r in att.items() if n != names[0]})  # a name left out
