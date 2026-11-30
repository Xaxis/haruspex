from haruspex.goals import canonical, exact_match, extension, predicate_for, reading, structure_of


def test_canonical_removes_redundancy():
    assert canonical("type=red/square | color=red") == "color=red"
    assert canonical("shape=square | color=red") == "color=red | shape=square"
    assert canonical("any | color=blue") == "any"


def test_predicate_for_roundtrip():
    for p in ["color=red", "shape=diamond", "type=blue/circle", "any", "color=red | shape=square", "region=nw", "shape=circle | region=se"]:
        t, r = extension(p)
        assert predicate_for(t, r) == canonical(p)
    assert predicate_for(frozenset(), frozenset()) is None
    odd = predicate_for(frozenset([0, 5, 10, 15]), frozenset())
    assert odd.startswith("other(")


def test_structure_and_matching():
    assert structure_of(None, None) == "none"
    assert structure_of("color=red", "color=blue") == "context"
    assert structure_of("color=red | shape=square", "color=red | shape=square") == "multiple"
    a = reading("type=red/square | color=red", "color=red")
    assert a["structure"] == "single"
    assert exact_match(a, reading("color=red", "color=red"))
    assert not exact_match(a, reading("shape=square", "shape=square"))
