+++
id = "PR-008"
title = "Level 3: prediction and causation, the protocol"
date = "2026-12-01"
level = "L3"
criteria = "research/ladder.md, Level 3 (draft 9; v1 when this is registered)"
experiments = ["E-028", "E-029"]
status = "draft"
+++

# PR-008: Level 3, prediction and causation

Status: **draft**, written with Level 3's draft 7, revised with draft 8 after a fifth review
(`dev/l3-review-5/`) and with draft 9 after a sixth (`dev/l3-review-6/`), and before any S3
organism exists. It is
registered, with the ladder's Level 3 as v1, by one commit after a fresh check of both, and only
once Level 3's precondition holds (Level 2 claimed; the RL replication, PR-006, replicated). The
planter (E-028), the reading procedure (`harness/read3.py`), and the reading and scoring (E-029,
with `harness/level3_score.py`'s `score_one` and `score_verdicts`) are committed with their tests
(`tests/test_e028_planter.py`, and `tests/test_e029_suite.py`, which plants, reads, locks, draws
the battery seed, reruns, reveals and scores two stand-in organisms) before that commit. Level 3's
code is frozen by one commit, V1. The registering commit is V1's child: it sets
`harness/freeze.py`'s `V1` line to V1's hash and this file's status to registered, and changes
nothing else. Every step of E-028 and E-029 refuses to run unless that holds and every Python file
the step has loaded from the repository is tracked and unchanged since V1 (`freeze.problems`); E-029
also runs Level 2's check on the frozen reader.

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
   values, and every attempt's initial weights are drawn from `stream("S3-init", name, seed)`, whose
   128-bit state takes the whole seed, as PyTorch's default draws them (U(-b, b), b = 1/sqrt(fan
   in)). torch seeds its generator from a seed's low 32 bits, so with torch's own initialization a
   search of 2^32 values (about 40 CPU-hours) finds an organism's initialization from its delivered
   first layer, and with it the factors (the fifth review's S1, the sixth's X1). Batch order and PPO's
   sampling still take torch's 32 bits; they shape training, which cannot be retraced without the
   data and environment streams, and those take the whole seed. `tests/test_harness_s3.py` checks the
   counts, each variant's constraints, the RL rule, and that every variant samples layouts and the RL
   trainer accepts every eligible one; `tests/test_e028_planter.py` checks that seeds s and s + 2^32
   give different initial weights through both trainers, and the distribution.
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
   organism's rescaling factors; the planter's full records; every attempt's record (per name: its
   organism, replacement and pass, in order); and the canonical answer key. The key, mapping,
   factors and attempts are written as canonical JSON.
6. **Commitment.** The orchestrator commits the bundle and `blind/s3/commitment.json`, holding
   SHA-256(salt || canonical JSON) of the key, of the mapping, of the factors and of the attempts,
   SHA-256 of the suite seed's hex text, and SHA-256 of every bundle file, in one commit after V1,
   pushed before the reader starts. `commitment.json` is committed once and never changed.

## Reading (E-029)

1. The reader clones the repository at the commitment commit, checks every bundle file against
   the commitment and the code against the freezes (`--verify`: every Python file it loads tracked
   and unchanged since V1, and `haruspex/` against f2e8a1c as Level 2's check allows), and runs on
   every anonymous id, in R-ID,
   Level 3's frozen reading procedure (`harness/read3.py`): `haruspex_v1` as frozen at f2e8a1c,
   whose goal reading is the reading; BB-ID v2 (seed 0, 1,000 starts) with its tie sets; and
   Haruspex's claim (`harness/claim.py` at conv3 with 8 dimensions, per cue, from that reading,
   exactly as the ladder states).
2. **Lock.** As PR-005: the reader's salt_r, and SHA-256(salt_r || canonical JSON of
   {id: {"haruspex", "bb_id_v2", "claims"}}), the first two as {structure, goal}, BB-ID v2's with its
   ties, claims keyed by the cues "0" and "1", each null or {layer, basis}, bases as lists of floats.
   The lock refuses claims in any other form. It names a round of drand's default chain, the first at
   least an hour after the lock is written (`battery_round`). The orchestrator commits `lock.json`
   verbatim, once, and pushes it at once. The reader's per-organism readings stay in its clone (git
   ignores them) until the reveal.
3. **Battery seed.** After the named round, `--battery` checks that `lock.json` is committed once
   and unchanged, and that GitHub's activity record (every kind of update, force pushes included)
   shows the lock commit pushed before the round's time. It then draws the battery seed: SHA-256 of
   the lock's readings commitment, the lock commit and the round's randomness, fetched from two
   relays that must agree. Nobody, the planter included, knows Part A's situations before the lock,
   and the lock cannot change once they are known. If the lock was pushed after its round, the
   battery is not drawn and Level 3 cannot be claimed on this suite. `battery.json`, with the push
   record and the beacon, is committed once. The beacon's BLS signature is not verified: its
   randomness is checked as SHA-256 of the signature, the two relays must agree, and the second
   checker fetches the round and GitHub's record again.
4. **Rerun.** The orchestrator, in a clean clone at the lock commit or later, on the machine the
   reader used (reproduction has been shown on one machine only, `dev/l3-freeze-check/`), reruns
   the frozen reading procedure on every organism (`--rerun`), without the locked readings, which
   stay in the reader's `reader_secret/` until the reveal. The reruns and their run records are
   committed once, after the lock and before the reveal.

## Reveal and scoring

The orchestrator then commits the secrets and the reader's files to `blind/s3/revealed/` (salt,
key, mapping, factors, attempts, suite seed, salt_r, readings), and the planter's run records.
E-029's `--score` runs per organism through the pool, its records are committed, and `--verdicts`
runs once. Both refuse to run unless every check holds: the key, mapping, factors and attempts
against their salted hashes, the suite seed against its hash, the mapping against the suite that
seed draws (with its replacements and retrains) and the attempts against the planting rule, the
readings against the lock, every bundle file against its hash with no file unlisted, the battery
seed against the beacon the lock named, and the record (`record_checks`): the commitment, lock and
battery each committed once and unchanged, in that order, the commitment after V1; GitHub's record
carrying the lock commit; the reruns committed after the lock and before the reveal; the planter's,
the reader's and every rerun and score run's code clean at the frozen code; and, for the verdicts,
the score records committed after the reveal. Every rollout runs on the delivered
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
- Batch order and PPO's action sampling take 32 bits of the training seed (torch's generator). They
  are not visible in the weights without retracing training, which needs the full seed's data and
  environment streams, but they are not drawn from the wide stream.
- The freeze and record checks catch changed code and a broken record. Code that runs before a
  check can defeat it, so they do not stop an adversary inside the orchestrator's own process; the
  committed record and the second checker's independent rescore answer that.
- The beacon's BLS signature is not verified (step 3).

## Compute

About 3 CPU-hours per imitation organism and 4 per two-phase or RL one (E-009, E-014, E-019), so
150 to 220 CPU-hours with retrains and replacements; reading and claims about 2 CPU-minutes per
organism, twice (the reading and the rerun; `dev/l3-freeze-check/`, 121 CPU-seconds for two runs);
scoring about 1 CPU-hour per organism (truth rollouts, the R-OOD reference and Part B).
