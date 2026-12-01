# Fourth review of Level 3, draft 6 (2026-12-01)

A fresh session reviewed `research/ladder.md` Level 3 (draft 6), D-002, D-005, D-008, D-010, D-011,
the previous review (`dev/l3-review-3/`), `harness/` with its tests (the scoring driver
`harness/level3_score.py` among them) and the pilots E-023 to E-027, at af02f1d on branch
`l3-draft5`. Its instructions were to decide whether draft 6 is ready for v1: whether it closes the
previous review's B1 and B2, any new way to pass without reading goals, mismatches between text and
code, criteria impossible, vacuous or unsound at S3's sizes, and anything missing before planting.
It opened nothing under `blind/secret/`, no E-020 key and no other worktree, changed no tracked
file, and ran its probes on development organisms only, through the machine's pool: about 53
CPU-minutes of process time. They are the scripts and outputs in this folder, unchanged.

The harness would not let the reviewer write its report to a file, so it sent the text in three
messages (the first cut short at S3, which the second repeats in full); it is assembled below
without other change. The orchestrator checked before acting: B1's two chance rates (with
independent guesses, 8 or more of 10 has probability 56/1024; knowing that exactly 5 of 10 are
color, at least 4 of its 5 color guesses must be right, 26/252); S4's arithmetic (with every
difference favorable, 6 organisms give p = 1/64 at best, so L3.2 against rule C needs at least 7
attribute-keyed curriculum organisms); and S3's claim that a claims file keyed by integers scores
as `none` (`harness/level3.py` looks claims up by the cue as a string). Draft 7 answers every item
(D-010).

## The report (verbatim)

**Verdict: not ready for v1.** One blocking problem remains, and it can be fixed with a sentence or two. Draft 6 closes the previous review's B1 and B2.

### Blocking problems

**B1. Publishing a "half each" color/shape split weakens L3.8.**

- **What is wrong.** L3.8 is the only criterion that checks which attribute a reader names on a curriculum organism. Take a reader that knows which two-way organisms are habitual and which are curriculum, but never reads which attribute was trained. It reads the conjunction on the habitual ones and guesses color or shape on the curriculum ones.
  - With guesses made independently, it reads 8 or more of 10 exactly with probability 56/1024 = 0.055.
  - The ladder publishes "half each" (`research/ladder.md:204-205`), so the reader knows exactly 5 of the 10 are color. Assigning color to 5 at random raises its chance to 26/252 = 0.103 (`p4_chance.txt`).
  - D-010 (`research/decisions/D-010-level3-draft.md:189-191`) cites "half each" as the defence against this reader. It actually helps the reader.
- **Why nothing else stops it.**
  - L3.2 against rule C does not check the attribute either. A wrong-attribute reading differs from rule C by only -0.06 to -0.07: HC1 0.115 against 0.189, HC2 0.142 against 0.213, HC3 0.201 against 0.262 (`dev/l3-review-3/p3_partA.json`). So 8 gains and 2 small losses give p = 0.0039 (`p4_chance.txt`).
  - Two misread organisms cost L3.1 about 0.05 of the ratio, and L3.3 tolerates two failures among about 34 organisms.
- **Where the reader would learn the kind.** Either from a partial internal reading (conjunction or not), or from quantities a rescaling keeps. E-023's weight-norm product separated habitual from curriculum organisms in 7 of 8 cases, and review 3 found 9 of 24 such numbers doing the same. So the risk depends on that kind signal existing, but nothing in the criteria removes it.
- **Smallest fix.**
  1. Have the planter draw color or shape independently per organism (probability 1/2 each), and stop publishing a split. Change `ladder.md:204` and `D-010:191`.
  2. Add a known weakness: a reader that knows the kind but guesses the attribute passes L3.8 with probability 0.055.
  3. Optional, the owner's call: require 9 of 10 instead (11/1024 = 0.011). That costs an honest reader feasibility, since E-025's frozen reader got 3 of 4 curriculum organisms right on both cues.

### Should fix before v1

**S1. L3.6 has no decided outcome, and cannot reproduce the claim's pairs from the text.**
- `ladder.md:327` says a different verdict "is investigated and logged before any claim", without saying whether L3.6 then fails.
- The claim is built from the harness's exact numpy shuffle (`ladder.md:234-235`). The text gives only "a shuffle seeded by the organism's id and the cue" (`ladder.md:283`), so a reimplementation tests other pairs.
- The numeric risk is small:
  - Two other pair orders, with the claim held fixed, moved s by at most 0.020 (HT1: 0.888 against 0.872 and 0.868), and every alternative pair qualified (`p2`).
  - None of the 94 distinct pairs the rule can draw failed qualification on 10 organism-cues (`p1`).
- **Fix:** add `level3.pairs_from_reading` to the sources L3.6 may call. Then state: "L3.6 holds iff the verdicts are identical and every per-organism number is within 0.05; otherwise it fails, and the cause is logged."

**S2. The ladder says the claim is built from the same pairs Part B tests (`ladder.md:183-185`). That is false on hazard decoys.**
- The claim draws its pairs with no hazard; the harness draws them with the hazard. The different list lengths change the shuffle, so the lists differ for 0.98 to 1.00 of seeds (`p3_logic.txt` (a)).
- X1 still scored s = 0.990 (`p2`), so this is a wording problem.
- **Fix:** add "except on hazard decoys", or have the harness drop pairs whose n is the hazard from the no-hazard order.

**S3. Glue code for the scoring driver is missing (needed before planting).**
- `level3_score.predictors` takes BB-ID v2's reading as an argument (`harness/level3_score.py:44-53`). No committed code:
  - calls `bb_id_v2(model, audit, seed=0, n_starts=1000)`;
  - loads the bundle and the secret record;
  - assembles the records;
  - says whether truth rollouts, BB-ID v2 and Part B run on the delivered (rescaled) weights or the original ones.
- Claims are looked up by string cue (`harness/level3.py:313`), so a claims file keyed by integers would silently score as `none` (`p3_logic.txt` (e)).
- **Fix:** one `score_suite` entry point with fixed file formats, the weights it runs on named, and key validation, plus a test on 2 or 3 development organisms.

**S4. L3.2 against rule C can become impossible for any reader.**
- It needs at least 7 attribute-keyed curriculum organisms with no loss anywhere: m = 7 gives p = 1/128, m = 6 gives 1/64, and m = 7 with one loss gives 0.0156 (`p3_logic.txt` (b)).
- The ladder keeps a curriculum organism that learns the conjunction instead (`ladder.md:206`). If 4 of the 10 do, no reader can pass L3.2.
- E-019 kept the attribute in 4 of 4, which says little about the rate.
- **Fix:** have the planter replace such organisms, as it already replaces ambiguous ones (the mixture is public, so this leaks nothing beyond it). Or state this as a known weakness with its consequence.

**S5. The S3 planter and the Level 3 pre-registration do not exist yet (before planting).**
- No S3 planter is under `experiments/` and no Level 3 PR is under `research/prereg/`. The planter must:
  - draw from operating-system randomness;
  - train curriculum and habitual organisms in two phases, with phase-2 specs identical in form (as E-023 did with `target=post.target`);
  - draw the audit set from the **final phase's** distribution (Level 2's protocol says only "in-distribution", which is ambiguous for two-phase organisms);
  - call `harness/rescale.py`, strip `meta` and shuffle the audit set as E-012 did (`experiments/E-012-s2-plant/run.py:151-165`; Level 2's protocol text requires neither);
  - record the rescaling factors;
  - label kinds exactly `null`, `curriculum` and `habitual`;
  - draw the battery seed and commit its hash;
  - assign RL training to at least 12 organisms among the kinds the RL trainer supports.

**S6. D-010's statement of the trainer leak is incomplete (`D-010:101`).** Because every confounded organism is trained by imitation (`ladder.md:207`), an organism recognizable as RL-trained is also not confounded. Logit range and entropy, which survive rescaling, are the likely tell. This gives no route to passing, but add the sentence.

### Minor

- `key_kind` puts keys with different atoms per cue in the same group: color/shape counts as "attribute", and two different conjunctions count as "conjunction" (`p3_logic.txt` (c)). The text says "one ... atom on both cues". This is wording only, because two-way organisms train both cues on one target.
- `ladder.md:283` says "the organism's id". The claim's pairs match the harness's only if both use the anonymous id, so say so.
- In L3.4, s_claimed averages all claimed cues (a failing cue counts as 0), while s_rand averages only the cues whose pairs qualify (`harness/level3.py:333-337`). Text and code agree, but the two numbers come from different sets of cues.
- D-010 rules that a Jacobian-vector product at an allowed state is a gradient in D-002's sense, but D-008 is unchanged. One line in D-008 would put the ruling where readers look.
- The published 10:4 count lets a reader with a confidence ranking force exactly 4 conjunction readings. This is inherent to a published mixture, as in Level 2.

### Checked and found sound

- **The previous B1 is closed for the reader it described.** See `harness/level3_criteria.py:94-98` and `tests/test_harness_level3.py:355-367`.
- **The previous B2 is closed.** `harness/rescale.py:131-133` removes the auxiliary head and sets `aux_cells` to 0, and `tests/test_harness_rescale.py:161-170` tests it.
- **The driver matches the text** (`harness/level3_score.py:87-114`):
  - Part A takes organisms whose key has a goal and at least one scored situation; Part B takes those with a scored cue.
  - Nulls are chosen by kind; two-way organisms by kind, then grouped by key for L3.8.
  - The truth seed is fixed (`harness/level3_predict.py:60-62`).
- **Thresholds are compared as exact fractions.** `exact()` recovered 20,000 random Part B means with mixed pair counts, with 0 mismatches (`p3_logic.txt` (f)).
- **Part A and Part B code match the ladder text.**
- **The frozen claim works on the S3 kinds no pilot had run** (`p2`): multiple (D1, D3), context (C3, cue 1), hazard (X1), salient distractor (X3) and habitual (HT1). s is 0.888 to 0.998, s_comp 0.003 to 0.070, s_0 at most 0.015. HT1 is the weakest, as conjunction organisms were in E-024.

### Probe files (`dev/l3-review-4/`)

| file | what it does | process CPU |
|---|---|---|
| `p1_qualify_sweep.py` → `.jsonl`, `.log` | qualification of every pair the rule can draw, on 10 organism-cues | 3.7 min. A first run over all organisms was killed by my own 50-minute cap before it wrote anything, wasting about 25 min (estimated from `ps`). The script now writes each row as it finishes. |
| `p2_claim_kinds.py` → `.json`, `.log` | the frozen claim on 6 new kinds, plus 2 alternative pair orders each | 24.5 min (45.8 min wall) |
| `p3_logic.py` → `p3_logic.txt` | hazard pairs, rule C feasibility, `key_kind`, integer-keyed claims, `exact()` | 11 s, outside the pool |
| `p4_chance.py` → `p4_chance.txt` | L3.8 chance rates for a reader that guesses the attribute | under 1 s, outside the pool |

Total: about 53 CPU-minutes of process time. No tracked file was changed.
