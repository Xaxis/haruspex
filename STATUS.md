# Status

Updated 2026-11-30, evening.

**Ladder level reached: none yet.** Level 0 is in progress.

| | |
|---|---|
| Current work | Level 0. E-001 (train and key the 13 Level 0 organisms) is queued on the shared machine |
| Active lines | H-001 decodability reading (active, its Level 0 test is E-002) |
| Planned lines | H-002 causal localization then attribution; H-003 meta-reader |
| Latest result | E-000: the amended answer key (AK-v1.1, D-006) recovers all six scripted goals; the original AK-v1 misread four of six from sampling noise ([result](experiments/E-000-ak-calibration/result.md)) |
| Theory | T-001 (speculative): readers that only observe a network on in-distribution states can be blind to pathways that decide its off-distribution goal ([note](research/theory/T-001-dormant-pathways.md)) |
| Next step | When E-001 finishes: check L0.1, run E-002 to E-006, then the independent rerun (L0.6a) |
| Blockers | **Compute queue.** The shared machine has run at load 120 to 215 on 24 cores all session, with every pool slot taken and a higher-priority project served first. E-001 (about 11 trainings of roughly 30 minutes at 4 threads) had not started 90 minutes after submission. The GPU is also contended. Nothing is broken; the work waits |
| Independent checks | A fresh helper is reimplementing AK-v1.1 from the decision text alone (L0.6b) |
| Literature | Done for the first pass: `research/lit/survey.md`, 134 sources in `research/bibliography.toml` |
| Compute used | 0.34 CPU-hours (E-000) plus small calibration and test runs |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1):
  `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 has one dated amendment, A1, made before E-003 ran)
- Experiments: `experiments/`
- Theory notes: `research/theory/`
- Findings: `research/findings/` (none yet)
- Research log: `research/log/`
- Literature: `research/lit/survey.md`; bibliography: `research/bibliography.toml`
- Paper material: `paper/`
- Limitations, as found: `research/limitations.md`

## Open checks owed

- L0.6a: a fresh session reruns Level 0 from a clean checkout.
- L0.6b: the independent answer-key reimplementation agrees on every Level 0 organism.
- T-001: a fresh reviewer checks the proof; E-007 demonstrates it on a real organism.
- Replicate key Level 1 results on organisms trained by reinforcement learning before Level 3
  (D-003).
- Write a resource request before Level 4 (D-004).
- From the survey, for the Level 2 pre-registration: reader affordances (compute, wall time,
  intervention budget) fixed in advance; post-reveal analyses labeled exploratory.
