import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from fractions import Fraction
from harness.level3_predict import signed_rank_p as P
# minimum m, all favorable
for m in range(4, 9):
    print("m", m, "all favorable p", P([1.0 + 0.01*i for i in range(m)])["p"])
# one loss: largest rank r tolerated at alpha 0.01, by m
for m in range(7, 16):
    ok = [r for r in range(1, m+1) if P([(-1 if i+1 == r else 1) * (i+1) for i in range(m)])["p"] < 0.01]
    print("m", m, "one loss tolerated only if its rank <=", max(ok) if ok else None)
# float ties: mathematically equal differences that floats do not tie
d_float = [47/50 - 44/50, 53/100 - 47/100, 0.10, 0.12, 0.2, 0.25, 0.3]
d_exact = [Fraction(47,50)-Fraction(44,50), Fraction(53,100)-Fraction(47,100), Fraction(1,10), Fraction(12,100), Fraction(1,5), Fraction(1,4), Fraction(3,10)]
print("float diffs", d_float[:2], "equal?", d_float[0] == d_float[1])
# make one loss so ties matter
d_float2 = [-d_float[0]] + d_float[1:]
d_exact2 = [float(-d_exact[0])] + [float(x) for x in d_exact[1:]]
print("p with float midranks", P(d_float2)["p"], " p with exact ties", P([round(x, 12) for x in d_exact2])["p"])
