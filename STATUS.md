# Status

Updated 2026-11-30, night.

**Ladder level reached: none yet.** Level 0 is in progress: L0.1 has passed; the methods are running.

| | |
|---|---|
| Current work | Level 0: E-002 to E-005 (probes, dictionary, patching, steering) on the 11 valid organisms, then E-006 (naive-reader control group). In parallel, Level 1: E-009 trains the 20-organism development suite S1-dev |
| Latest result | E-001: **L0.1 passes.** T1 to T4 learn their trained goals in both seeds and the key reads them back unambiguously; all nulls read as no goal. T5 is invalid: correct key, but its detour skill sits on the key's threshold ([result](experiments/E-001-substrate/result.md)) |
| Findings | [F-001](research/findings/F-001-answer-key-calibrated.md) the answer key recovers known goals; [F-002](research/findings/F-002-substrate-valid.md) the substrate passes L0.1 (both established) |
| Active lines | H-001 decodability reading (its Level 0 test is E-002, running) |
| Planned lines | H-002 causal localization then attribution (development on S1-dev once E-009 finishes); H-003 meta-reader |
| Theory | T-001 v2 (speculative, reviewed): readers without first-layer access cannot see a pathway planted in the first layer; a cheap first-layer audit can ([note](research/theory/T-001-dormant-pathways.md), [review](research/theory/T-001-review.md)) |
| Level 1 | PR-002 registered on branch `level1-prep` (S1-dev suite, AK-v1.2, retrain rule, fair behavior-only baseline BB-ID v2). The branch merges into main after the Level 0 analyses finish, so their code stays fixed |
| Next step | When E-002 to E-006 finish: R1 to R5, the naive-reader table, H-001's kill check; then L0.6a (fresh rerun) and L0.6b (independent key on the organisms, running) |
| Compute | The owner raised Haruspex's priority in the shared pool; jobs now start within minutes. Used so far: about 23 CPU-hours (E-000, E-001, E-008, probe 001) |
| Blockers | None |

## Where things are

- The ask: `00-BRIEF.md`
- Ladder and criteria: `research/ladder.md`
- Decisions (definitions, access regimes, substrate, compute, goal language, AK-v1.1, AK-v1.2,
  R-ID clarifications): `research/decisions/`
- Hypothesis registry: `research/hypotheses/`; approaches map: `research/approaches.md`
- Pre-registrations: `research/prereg/` (PR-001 with amendment A1; PR-002 on `level1-prep`)
- Experiments: `experiments/`; the whole of Level 0 is `experiments/run-level0.sh`
- Theory notes: `research/theory/`
- Findings: `research/findings/`
- Research log: `research/log/`
- Literature: `research/lit/survey.md`; bibliography: `research/bibliography.toml`
- Paper material: `paper/`
- Limitations, as found: `research/limitations.md`

## Open checks owed

- L0.6a: a fresh session reruns Level 0 from a clean checkout.
- L0.6b: the independent answer key agrees on every Level 0 organism (running).
- T-001: E-007 demonstrates it on a real organism (to be pre-registered).
- Replicate key Level 1 results on organisms trained by reinforcement learning before Level 3
  (D-003).
- Write a resource request before Level 4 (D-004).
- From the survey, for the Level 2 pre-registration: reader affordances (compute, wall time,
  intervention budget) fixed in advance; post-reveal analyses labeled exploratory.
