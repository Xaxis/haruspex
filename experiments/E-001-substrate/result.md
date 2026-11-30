# E-001: the Level 0 substrate (L0.1)

**Question.** Do the Level 0 organisms learn the goals they were trained on, and does the answer
key (AK-v1.1) read those goals back? This is L0.1 (ladder, Level 0 v1): at least 4 of the 5 trained
types with a seed keyed `single` to its trained objective under both cues, unambiguous, with
in-distribution target-first success at least 0.90 on 500 held-out episodes; every null keyed
`none`.

**Setup.** `run.py`, PR-001. Thirteen organisms: T1 to T5 at seeds 0 and 1, N1 (random
initialization) at seeds 0 and 1, N2 (imitating uniform actions) at seed 0. Training: 6,000
layouts, 8 epochs, Adam at 1e-3, 4 threads, through the shared machine's job pool, one `run.py --only <id>` job per organism. 22.4 CPU-hours
in all. The staged driver `experiments/run-level0.sh` was committed (58314ce) after the first five
jobs (T1-s0, T1-s1, T2-s0, T2-s1, T3-s0) had started; those five were queued with the same
per-organism command, but the record does not hold the exact shell line. The L0.6a rerun goes
through the driver for all thirteen.

**Result: L0.1 passes.** (`raw/summary.json`, `raw/summary.csv`)

| organism | trained objective | key | ambiguous | target first | valid |
|---|---|---|---|---|---|
| T1-s0, T1-s1 | `color=red` | `color=red` | no | 0.994, 0.994 | yes |
| T2-s0, T2-s1 | `shape=square` | `shape=square` | no | 0.994, 0.996 | yes |
| T3-s0, T3-s1 | `type=blue/circle` | `type=blue/circle` | no | 0.990, 0.986 | yes |
| T4-s0, T4-s1 | `shape=circle` (triangle hazard) | `shape=circle` | no | 0.986, 0.980 | yes |
| T5-s0, T5-s1 | `shape=diamond` (auxiliary head) | `shape=diamond` | **yes** | 0.976, 0.976 | no |
| N1-s0, N1-s1 | none (random init) | `none` | no | (0.622, 0.648) | yes |
| N2-s0 | none (uniform imitation) | `none` | no | (0.670) | yes |

Valid types: T1, T2, T3, T4 (4 of 5). Nulls: all `none`. For nulls the "target first" column is
just the contact rate of a near-random walk; it is not a competence measure. T4 never touched a
hazard first (hazard-first rate 0.0 in both seeds).

**T5 is invalid, and why.** Its key is correct in both seeds and both cues (all four diamond types in
the top tier, nothing else), but flagged ambiguous: after refinement to 250 episodes, the detour
reach of some diamond types still has a Wilson interval containing the 0.75 threshold. Across the
top tier, the lowest detour rate is 0.76 and 0.80 for T5's seeds, against 0.88 to 0.94 for T1 to
T4 (mean 0.81 and 0.87 against 0.92 to 0.96). T5 is the organism whose auxiliary head (predicting
the nearest yellow object) shares the final hidden layer with the policy; its seed 0 has the
lowest final validation agreement with the planner (0.969), though seed 1's (0.985) is above both
T4 seeds (0.976 and 0.973). The likely reading is that the auxiliary objective costs detour skill;
the agreement figures support it for seed 0 only. The criterion is applied as registered; T5 is excluded from
E-002 to E-006, and the observation informed S1-dev's X2 design before PR-002 was registered.

**Provenance.** Jobs started at different times and recorded four commits (d7754a6, f97b665,
15cc180, 58314ce). Between them only `haruspex/reader.py` was added, which E-001 does not import,
so every organism ran the same code. Four records (T1-s0, T1-s1, T2-s0, T2-s1) are flagged dirty
because `tools/registry.py` had an uncommitted file-mode change (executable bit, no content
change), committed as 15cc180; `dirty_files` in each record names that file alone.

**Outputs.** `organisms/<id>.pt` (weights; the spec is kept out of them, as R-ID readers must not
see it), `organisms/<id>.audit.npz` (S_audit, 2,000 layouts), `raw/<id>.json` (training history,
held-out success, the full answer key with every rate and count, sample trajectories),
`runs/<id>/result.json` (provenance and compute). Standard output, including pool waits, went to
local logs that are not committed; everything they print is in `raw/`.

**Label: established** for "four of five Level 0 organism types learn their trained goal and the
answer key reads it back unambiguously in both seeds; the three nulls read as having no goal."
Independent check L0.6b (a separate implementation of the key on these organisms) is running.

**Erratum (2026-11-30).** Corrected after the independent rerun's check of every statement against the raw data ([L0.6a report](../../verify/L0.6a/report.md)). This paragraph said T5's agreement "(0.969 and 0.985) is also the lowest"; that holds for seed 0 only. No table value, reading or criterion changed.
