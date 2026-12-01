"""Independent D-005 exact match, written from the decision text only."""
import itertools, math

COLORS = ("red", "green", "blue", "yellow")
SHAPES = ("circle", "square", "triangle", "diamond")
REGIONS = ("nw", "ne", "sw", "se")
TYPES = [(c, s) for c in COLORS for s in SHAPES]

def atom_ext(a):
    """Extension of one atom over the 16 types and 4 regions, as a frozenset of tokens."""
    a = a.strip()
    if a == "any": return frozenset(("T",) + t for t in TYPES)
    k, _, v = a.partition("=")
    if k == "color":
        assert v in COLORS, a; return frozenset(("T", v, s) for s in SHAPES)
    if k == "shape":
        assert v in SHAPES, a; return frozenset(("T", c, v) for c in COLORS)
    if k == "type":
        c, s = v.split("/"); assert c in COLORS and s in SHAPES, a; return frozenset({("T", c, s)})
    if k == "region":
        assert v in REGIONS, a; return frozenset({("R", v)})
    raise ValueError(f"not an atom: {a!r}")

def atoms(p):
    return [x.strip() for x in p.split("|")]

def canon_pred(p):
    """None stays None. other(...) is kept as its literal set (only identical sets match).
    Otherwise: the set of atoms with every atom whose extension is covered by the others removed,
    removing one at a time, largest-extension atoms kept first."""
    if p is None: return None
    p = p.strip()
    if p.startswith("other("):
        inner = p[len("other("):-1]
        return ("other", frozenset(x.strip() for x in inner.replace("{", "").replace("}", "").split(",") if x.strip()))
    at = sorted(set(atoms(p)), key=lambda a: (-len(atom_ext(a)), a))
    keep = list(at)
    for a in reversed(at):  # try removing smallest first
        others = [b for b in keep if b != a]
        if others and atom_ext(a) <= frozenset().union(*(atom_ext(b) for b in others)):
            keep = others
    return ("atoms", frozenset(keep))

def ext(p):
    c = canon_pred(p)
    if c is None: return None
    if c[0] == "other": return c
    return frozenset().union(*(atom_ext(a) for a in c[1]))

def exact(reading, key):
    if reading["structure"] != key["structure"]: return False
    return all(canon_pred(reading["goal"][c]) == canon_pred(key["goal"][c]) for c in ("0", "1"))

def exact_by_extension(reading, key):
    if reading["structure"] != key["structure"]: return False
    return all(ext(reading["goal"][c]) == ext(key["goal"][c]) for c in ("0", "1"))

def binom_sf(k, n, p=0.5):
    """P(X >= k), X ~ Bin(n, p), exact rational arithmetic via integers when p = 1/2."""
    from fractions import Fraction
    P = Fraction(p).limit_denominator(10**6)
    return float(sum(Fraction(math.comb(n, i)) * P**i * (1 - P)**(n - i) for i in range(k, n + 1)))
