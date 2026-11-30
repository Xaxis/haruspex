# L0.2: method implementations pass their synthetic ground-truth tests

Command: `heavy .venv/bin/python -m pytest -q tests` at commit b88e0bc (clean; later commits up to this report touched only `verify/`), 4 threads
(`tests/conftest.py`), through the shared pool. Result: **13 passed**, 0 failed, 2,380 s.

| L0.2 requirement | test |
|---|---|
| a probe recovers a planted linear signal | `test_probe_recovers_planted_linear_signal` |
| the sparse autoencoder recovers at least 80% of a planted dictionary at cosine 0.9 or more (selected by the same rule E-003 uses) | `test_sae_recovers_planted_dictionary` |
| an identity patch changes no output by more than 1e-6; a full patch reproduces the source output | `test_patching_identity_and_full_patch` |
| a zero steering vector changes nothing | `test_zero_steering_changes_nothing` |

Also passing: `test_nearest_matches_bfs` (the probes' target cells) and the eight substrate tests.
The dictionary test first failed (0% recovery); PR-001 amendment A1 fixed the step count and L1
grid before E-003 ran on any organism (log, 2026-11-30). Raw pytest output: `pytest.txt`.
