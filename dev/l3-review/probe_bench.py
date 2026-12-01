import sys, time; sys.path.insert(0, ".")
import os; os.environ["OMP_NUM_THREADS"]="4"
import numpy as np
from haruspex import methods as M
rng = np.random.default_rng(0)
for d in (64, 891):
    X = (rng.random((20000, d)) < 0.1).astype(np.float32); y = rng.integers(49, size=20000)
    W = rng.normal(size=(d, 49)); y = (X @ W + rng.normal(size=(20000,49))).argmax(1)
    t0 = time.time(); acc = M.fit_probe(X[:16000], y[:16000], X[16000:], y[16000:]); print(d, round(acc,3), f"{time.time()-t0:.1f}s", flush=True)
