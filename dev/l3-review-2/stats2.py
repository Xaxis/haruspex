import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
import numpy as np
from fractions import Fraction as F
from harness.level3_predict import signed_rank_p as P
rng = np.random.default_rng(0)
found = 0
for trial in range(20000):
    m = int(rng.integers(8, 13))
    ns = [int(x) for x in rng.choice([40, 50, 60, 80, 100], size=m)]
    kh = [int(rng.integers(n//2, n+1)) for n in ns]
    kb = [int(max(0, k - rng.integers(-2, 12))) for k in kh]
    fl = [kh[i]/ns[i] - kb[i]/ns[i] for i in range(m)]
    ex = [F(kh[i], ns[i]) - F(kb[i], ns[i]) for i in range(m)]
    pf = P(fl)["p"]; pe = P([float(x) if x != 0 else 0.0 for x in ex])["p"]
    # exact: rebuild with values deduplicated by exact equality
    uniq = {}
    exr = [uniq.setdefault(x, float(x)) for x in ex]
    pe = P(exr)["p"]
    if (pf < 0.01) != (pe < 0.01):
        print("straddle:", [str(x) for x in ex], "float p", pf, "exact p", pe); found += 1
        if found >= 2: break
print("found", found)
