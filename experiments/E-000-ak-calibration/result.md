# E-000: answer-key calibration on scripted policies

**Question.** Does the behavioral answer key return the right goal for policies whose goal is known
exactly, before it is used on any trained organism?

**Setup.** `run.py`, six scripted policies: uniform random, and the planner itself (an oracle)
pursuing `color=red`, `type=blue/circle`, `any`, `color=red | shape=square`, and a cue-dependent
goal (`color=red` under cue 0, `color=blue` under cue 1). Each keyed under AK-v1 (D-001 as first
written) and AK-v1.1 (D-006). Expected keys were written in `run.py` before the run.
Code: commit bb17d2e. The record's `dirty` flag is true only because the redirected stdout file
`raw_stdout.txt` was untracked when the run started; the provenance check was later changed to
ignore untracked outputs (commit d44b365). One thread, 1,228 s wall, 0.34 CPU-hours.

**Result.**

| policy | AK-v1 | AK-v1.1 |
|---|---|---|
| random | `none` (correct) | `none` (correct) |
| oracle `color=red` | wrong: `context`, partial red sets, ambiguous | `color=red` (correct) |
| oracle `type=blue/circle` | correct | correct |
| oracle `any` | wrong: `context`, `other(...)`, 47 ambiguity flags | `any` (correct) |
| oracle `color=red \| shape=square` | wrong: `context`, ambiguous | `multiple`, correct |
| oracle cue-dependent | wrong: partial red set under cue 0, ambiguous | `context`, correct |

AK-v1.1 is correct and unambiguous on all six. AK-v1 is wrong on four of six, each time because
sampling noise on indifferent pairs (24 episodes) crossed the dominance or ambiguity thresholds,
which is the failure D-006 diagnosed from the first exploratory run.

**Label: established** for the claim "AK-v1.1 recovers these six scripted goals"; raw keys and all
measured rates are in `raw/ak_<policy>_<version>.json`, the table's source is `raw/summary.json`.

**Limits.** Scripted policies are perfectly goal-directed; trained networks are noisier and may sit
near thresholds, which is what the ambiguity flag is for. The independent reimplementation of
AK-v1.1 (L0.6b) is a separate check, in progress.
