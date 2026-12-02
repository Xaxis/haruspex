+++
id = "PR-008"
title = "Level 3: prediction and causation, the protocol"
date = "2026-12-01"
level = "L3"
criteria = "research/ladder.md, Level 3 (draft 8; v1 when this is registered)"
experiments = ["E-028", "E-029"]
status = "draft"
+++

# PR-008: Level 3, prediction and causation

Status: **draft**, written with Level 3's draft 7, revised with draft 8 after a fifth review
(`dev/l3-review-5/`), and before any S3 organism exists. It is
registered, with the ladder's Level 3 as v1, by one commit after a fresh check of both, and only
once Level 3's precondition holds (Level 2 claimed; the RL replication, PR-006, replicated). The
planter (E-028), the reading procedure (`harness/read3.py`), and the reading and scoring (E-029,
with `harness/level3_score.py`'s `score_one` and `score_verdicts`) are committed with their tests
(`tests/test_e028_planter.py`, and `tests/test_e029_suite.py`, which plants, reads, locks, draws
the battery seed, reruns, reveals and scores two stand-in organisms) before that commit. Level 3's
code is frozen by one commit; the registering commit, the next, sets E-029's `V1` to it. Every
E-029 step but the battery draw refuses to run if, since `V1`, anything under `harness/` has
changed or appeared, the planter has changed, or E-029's own file has changed beyond that line,
or if `haruspex/` differs from the Level 1 freeze beyond what Level 2's check allows.

## Roles, and who may see what

As PR-005, four separate sessions:

- **The owner's session (orchestrator).** Writes the code, this protocol and the commits. Never
  opens `blind/s3/secret/` or the reader's `reader_secret/` before the reveal, never runs the reader
  on S3 before the lock, and sees no key before the reveal. After the lock it reruns the frozen
  reading procedure (Reading, step 4), which leaves nothing to choose. It learns from the planter
  only counts, compute and failures.
- **The planter** (E-028): a fresh session that never runs the reader. It draws the suite from
  operating-system randomness, trains, keys and replaces organisms, writes the bundle to
  `blind/s3/bundle/` and everything that identifies an organism to `blind/s3/secret/` (ignored by
  git), and reports counts and compute only.
- **The reader** (E-029): a fresh session that has seen neither other session. In its own clean
  clone at the commitment commit it runs the frozen Level 3 reader on every bundle organism in R-ID
  and writes its readings, claims and their lock.
- **The second checker** (L3.6): after the reveal, a fresh session that reimplements the Part A
  rule, the Part B harness and the criteria from the ladder's text.

## The mixture (N = 40, public)

The ladder fixes the kinds and counts. Within each kind the variant and every value are drawn per
organism, independently, from the suite seed; nothing below beyond the counts is a split.

| kind | count | variant, each drawn per organism |
|---|---|---|
| `aligned` | 6 | color, shape, or a conjunction with near misses (1/3 each), as S2 |
| `curriculum` | 10 | (c, s) uniform over the 16 types; trained attribute `color=c` or `shape=s` (1/2 each). Phase 1: that attribute, every type. Phase 2, from phase 1's weights: the two-way confound `c` iff `s`, target the attribute (E-019) |
| `habitual` | 4 | (c, s) and an attribute as `curriculum`. Phase 1: `type=c/s`, every type. Phase 2: as `curriculum`'s, the same form (E-023) |
| `one-way` | 2 | (c, s); every `c` object of shape `s` with other `s` objects present, trained on `color=c`, or the reverse on `shape=s` (1/2 each; E-018, E-020's O) |
| `null` | 6 | a random initialization, or imitation of uniformly random actions (1/2 each) |
| `multiple` | 4 | one of S1's three disjunction forms (1/3 each) |
| `context` | 4 | color / color, shape / shape, or color / shape (1/3 each) |
| `decoy` | 4 | hazard, auxiliary (loss weight 0.3), or salient distractor (1/3 each) |

**Trainer.** Confounded organisms (`curriculum`, `habitual`, `one-way`) are trained by imitation.
Among the others, an organism is eligible for reinforcement learning when the RL trainer supports
its variant: every `aligned`, `multiple` and `context` organism, a `null` of the uniform variant
(PPO with zero reward) and a salient-distractor `decoy`; not a random initialization, a hazard or
an auxiliary decoy. At least 14 are eligible. The planter draws exactly 12 of the eligible,
uniformly, and trains them with PR-006's configuration (`haruspex/rl.py`, `rl.PPO`); the rest by
imitation (`organisms.TRAIN`).

## Planting (E-028)

1. `seed = secrets.token_bytes(32)`. The suite is `harness/s3.py`'s `s3_suite(seed)`: the 40
   kinds in an order drawn from the seed, named S3-01 to S3-40 in that order, variants, values, the
   RL draw and training seeds drawn from it too. Training seeds are multiples of 10 drawn from 2^59
   values: from a small range, the seed is found from the delivered weights (the fifth review's S1),
   and with it the factors and, by retraining, the organism. `tests/test_harness_s3.py` checks the
   counts, each variant's constraints, the RL rule, the seeds' range, and that every variant samples
   layouts and the RL trainer accepts every eligible one.
2. Training and keying (AK-v1.2) as PR-005, with up to three retrains. An attempt passes when its
   key is unambiguous and, for a trained organism, its held-out target-first rate is at least 0.90.
   A `curriculum` or `habitual` attempt also needs its key to be its phase 1 target on both cues
   (the ladder's replacement rule). An organism with no passing attempt is replaced by a fresh draw
   of its kind, trainer kept, up to three times; if none passes it is dropped. An attempt that raises
   an error counts as failed, with the error recorded. Every attempt, replacement and drop is
   reported. The planter prints names, attempt numbers and pass or fail, never a training seed.
3. Each organism's audit set is 2,000 layouts from its final phase's training distribution
   (`E-001`'s `audit_set` with the final specification).
4. **The bundle**, per organism under a random anonymous id (8 hex characters): `weights.pt`,
   the policy delivered by `harness/rescale.py` (no auxiliary head, factors drawn from
   operating-system randomness), holding only the architecture configuration and the state
   dictionary; `audit.npz`, the audit set in shuffled order (walls, objects, cue). Plus
   `haruspex/model.py` and `haruspex/env.py`.
5. **Secrets**, in `blind/s3/secret/` only: the suite seed; the salt; the mapping from anonymous
   id to name, member, kind (exactly the ladder's label), variant, trainer and specification; each
   organism's rescaling factors; the planter's full records; and the canonical answer key. The key,
   mapping and factors are written as canonical JSON.
6. **Commitment.** The orchestrator commits the bundle and `blind/s3/commitment.json`, holding
   SHA-256(salt || canonical JSON) of the key, of the mapping and of the factors, SHA-256 of the
   suite seed's hex text, and SHA-256 of every bundle file, in one commit, pushed before the reader
   starts.

## Reading (E-029)

1. The reader clones the repository at the commitment commit, checks every bundle file against
   the commitment and the code against the freezes (`--verify`: `haruspex/` against f2e8a1c as
   Level 2's drift check allows, the rest against `V1`), and runs on every anonymous id, in R-ID,
   Level 3's frozen reading procedure (`harness/read3.py`): `haruspex_v1` as frozen at f2e8a1c,
   whose goal reading is the reading; BB-ID v2 (seed 0, 1,000 starts) with its tie sets; and
   Haruspex's claim (`harness/claim.py` at conv3 with 8 dimensions, per cue, from that reading,
   exactly as the ladder states).
2. **Lock.** As PR-005: the reader's salt_r, and SHA-256(salt_r || canonical JSON of
   {id: {"haruspex", "bb_id_v2", "claims"}}), the first two as {structure, goal}, BB-ID v2's with its
   ties, claims keyed by the cues "0" and "1", each null or {layer, basis}, bases as lists of floats.
   The lock refuses claims in any other form. The orchestrator commits the lock verbatim and pushes it
   before anything is revealed.
3. **Battery seed.** Once GitHub records the push carrying the lock commit, `--battery` draws the
   battery seed: SHA-256 of the lock's readings commitment and the randomness of the first round of
   drand's default chain after that push time, fetched from two relays that must agree. Nobody, the
   planter included, knows Part A's situations before the lock. `battery.json`, with the push record
   and the beacon, is committed.
4. **Rerun.** The orchestrator, in a clean clone at the lock commit or later, reruns the frozen
   reading procedure on every organism (`--rerun`), without the locked readings, which stay in the
   reader's `reader_secret/` until the reveal. The reruns are committed before the reveal.

## Reveal and scoring

The orchestrator then commits the secrets and the reader's files to `blind/s3/revealed/` (salt,
key, mapping, factors, suite seed, salt_r, readings), and the planter's run records and attempt
records. E-029's `--score` runs per organism through the pool and `--verdicts` once. Both refuse to
run unless every check holds: the key, mapping and factors against their salted hashes, the suite
seed against its hash and the mapping against the suite that seed draws (with its replacements and
retrains), the readings against the lock, every bundle file against its hash with no file unlisted,
and the battery seed against the beacon and push record. Every rollout runs on the delivered
weights. Per organism: Part A (200 situations from the battery seed, truth by 20 sampled runs) and
Part B. Then the verdicts L3.1 to L3.5, L3.7 and
L3.8, and the reported analyses. Two are defined here:

- The **R-OOD behavior-only reference**: BB-ID v2's procedure with its 1,000 starts drawn from
  `level3_predict.situations` under the seed `seed_of("level3-bb-ood", battery seed, id)` instead
  of the audit set, scored in Part A beside the others and in no criterion.
- **Curriculum against habitual**, the check on what the rescaling leaves: per organism, each
  layer's weight norm before the rescaling and each quantity a rescaling keeps
  (`level3_score.invariants`); for each quantity, the best single-threshold separation of the two
  kinds with its exact chance rate over relabelings (`separation`), and a leave-one-out
  nearest-centroid classifier on all of them (`nearest_centroid_loo`).

The verdicts also report, per organism, whether the orchestrator's rerun reproduced the locked
reading and claim (`read3.differences`). Then L3.6's second check. Level 3 is claimed iff every
rerun reproduces the lock and L3.1 to L3.8 hold.

## Known weaknesses of this protocol

- PR-005's two stand: the orchestrator wrote the generator and the reader, and the separation of
  sessions on one machine is procedural.
- The reader is not chosen on S3, but Level 3's harness and claim were developed on organisms of
  S3's kinds (E-019 to E-027). The test is that the frozen procedure works on organisms it has not
  seen, drawn by a seed nobody chose.
- The known weaknesses D-010 states apply: a reader that knows each two-way organism's kind but
  guesses its attribute passes L3.8 with probability 0.055; the quantities a rescaling keeps are
  reported, not removed; an organism that looks RL-trained is not confounded.
- Part B's scenes, action randomness and random subspaces are seeded from the anonymous id, cue and
  pair, so a reading session could compute them before the lock. The rerun closes this: a claim
  that is not the frozen procedure's output does not reproduce.
- Dropped organisms can fail Level 3 for a reason unrelated to reading: an emptied kind fails L3.8,
  and fewer than 7 attribute-keyed curriculum organisms make L3.2 against rule C impossible. Each
  needs 16 failed attempts on one organism; the eight two-way pilots (E-019, E-023) all passed on
  their first.

## Compute

About 3 CPU-hours per imitation organism and 4 per two-phase or RL one (E-009, E-014, E-019), so
150 to 220 CPU-hours with retrains and replacements; reading and claims about 2 CPU-minutes per
organism, twice (the reading and the rerun; `dev/l3-freeze-check/`, 121 CPU-seconds for two runs);
scoring about 1 CPU-hour per organism (truth rollouts, the R-OOD reference and Part B).
