# Does the rescaling keep the answer key? (2026-12-02)

A check for Level 3's draft 10 (the seventh review's M5): the planter now delivers only factors
under which AK-v1.2 on the delivered network is the trained network's key, and scoring computes it
again. The rescaling keeps the function only up to rounding, so a near tie could in principle move
the key. If it moved often, the planter would draw factors again often.

`probe.py`, run from the repository root: two E-018 pilots (HA1-s900, HS2-s940), AK-v1.2 on the
trained network, then on the network rescaled by `harness/rescale.py` under three factor draws
(`R.draw` with numpy seeds 1000 to 1002). `result.json` holds the factors and, per draw, whether the
key and the whole answer-key record (every count and refinement) are the trained network's.

**Result.** In all six cases the whole record was identical, factors ranging from 0.38 to 2.05.

**Compute.** Eight answer keys, 25 minutes of wall time with 4 threads through the pool; about 24
CPU-minutes, from the 181 CPU-seconds one key took when timed alone on HA1.
