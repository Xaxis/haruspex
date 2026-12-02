# Sixth review of Level 3: draft 8's fixes (2026-12-02)

A fresh session checked, at 5f72cda on branch `l3-draft5`, whether draft 8 closes each item of the
fifth review (`dev/l3-review-5/`) and whether the mechanisms it adds open new holes: the wide
training seeds, the commitment and mapping check, the battery seed from a beacon, the rerun, the
freeze check, and agreement between the ladder, PR-008 and the code. It opened nothing under
`blind/`, no E-020 key and no other worktree, and changed no tracked file. Its five probes are the
scripts and outputs in this folder; all ran single-threaded on development organisms, directly
rather than through the pool, about 5 CPU-minutes in all (the longest, p1, 3.7 minutes of one
core). p3 worked in a temporary sparse clone inside this folder, deleted when it finished.

## The report

**Verdict: not ready to freeze.** Draft 8 closes B1, S2, S3 and seven of the eight minor items. It
does not close S1, because torch uses only 32 bits of a seed. Two of the new mechanisms, the battery
binding and the freeze check, have holes in files the freeze covers, so they also have to be fixed
before V1.

### Blocking

**X1. S1 is not closed: torch's CPU generator uses only the low 32 bits of a seed.**

- **Where:**
  - `harness/s3.py:32,85-86` (`SEED_RANGE`, `_seed`).
  - `haruspex/organisms.py:486` (`make_model`) and `:517` (batch order).
  - `haruspex/rl.py:31` (imports `make_model` by name), `:103`, `:107`, `:110`.
  - Texts that state the protection: `research/ladder.md:175`, `:244-246`, `:232-233`;
    `PR-008:72-75`; `D-010:301-308`; `F-008:43`.
  - Tests that check the integer's size, not the protection: `tests/test_harness_s3.py:119-123`,
    `tests/test_e028_planter.py:75`.
- **How checked (p1, p1b, p2):**
  - Five seeds drawn with `s3._seed` (60 to 63 bits). On torch 2.15.0+cpu, `make_model(s)` is
    identical to `make_model(s mod 2^32)` and to `make_model(s mod 2^32 + 12345 * 2^32)`. The same
    holds through `rl.train` (a random-init null) and for `torch.Generator().manual_seed` (batch
    order). `make_model(s + 1)` differs (p1, a).
  - S3's seeds (10x + r, r = 0 to 3) reach every residue mod 2^32. Each residue is shared by 2^29
    full seeds (p1, b).
  - PPO organisms, which review 5 did not probe, keep their initialization even more strongly.
    E-014's T1 and M1, delivered through `rescale`, have cosine 0.48 and 0.52 with their
    initialization (z 26.9 and 29.1). The 14 imitation organisms are at 0.22 to 0.34 (p1, c).
  - Search cost: a loop with a private generator reproduces conv1 exactly and costs 33.5 CPU-µs per
    candidate. All 2^32 candidates take about 40 CPU-hours, roughly 2 hours on this box's 24 cores
    (p1b).
  - Search result: among 200,001 random 32-bit candidates plus the true residue, the true residue
    ranks first for HC3 (the smallest z: 0.224 against at most 0.087 for the others; p1b, and p1,
    e) and for T1 (p1, e). The expected largest z among 2^32 wrong seeds is 6.66; the smallest true
    z is 12.6.
- **Why it matters:**
  - The residue fixes every layer's initialization, which is all review 5's p4 needed. The
    rescaling factors and per-layer norms come back, so ladder:232-233's "say little about the
    kind" fails against this search. In fairness, the product the rescaling keeps already
    separated 7 of 8 pilots in E-023, so the extra information about kind is modest.
  - Retraining needs the full seed: 2^29 candidates per residue, times 40 names. The first audit
    layout's walls and cue do not depend on the specification, and the true pair is found (p2,
    HC1; 43 of 5,000 wrong seeds with the same residue also hit, so a hit needs a second check).
    The check costs 393 µs per candidate in Python, about 2,300 CPU-hours in all. A compiled loop
    would be far cheaper, but this review did not build one, and neither review ran a retraining.
  - With S2's rerun, the frozen reader cannot use any of this. What is lost is the record's claim
    that the keys are out of reach before the reveal. Combined with X2, someone who knows the keys
    can also evaluate candidate battery seeds exactly.
  - It cannot be fixed after `--seed`.
- **Smallest fix:**
  - In E-028's `train_entry`, wrap both `O.make_model` and `rl.make_model`. After the original
    builds the model, redraw every Conv2d and Linear weight and bias from
    `O.stream("S3-init", spec.name, seed)` as U(-1/sqrt(fan_in), 1/sqrt(fan_in)). That is PyTorch's
    default for both, so the training distribution is unchanged. Phase 2 still starts from phase
    1's weights.
  - Replace the range test with one that asserts the property: s and s + 2^32 give different
    initial weights, and a delivered conv1's cosine with `torch.manual_seed(s mod 2^32)`'s
    initialization is at chance.
  - Correct the five texts listed above to say what protects the seed.
  - The batch-order and PPO action-sampling generators stay 32-bit. They leave no direct trace in
    the weights, and retraining needs the full seed's data stream.

### Should fix before V1

Each sits in a file the freeze covers.

**X2. The battery seed is not bound to the committed lock, and nothing checks the push record.**
M5 is only partly closed.

- **Where:** `experiments/E-029-s3-read/run.py:158-164` (`lock_commit`), `:167-202` (`battery`),
  `:205-206` (`_committed`); `harness/level3_score.py:166-177` (`check_battery`);
  `experiments/E-010-s1test/run.py:97` (`activity_type=push`).
- **Edited lock:** `battery()` takes the push time from the commit that first added `lock.json`, but
  the readings commitment from the working tree's `lock.json`. Nothing requires the two to match.
  Whoever holds salt_r can wait for the round's randomness, try many salt_r values (two SHA-256 per
  candidate) and write a new `lock.json` with the one that gives a battery seed they like. In p4 (b),
  this edited lock passes every check, with a different seed.
- **Push time:** `check_battery` only checks that the battery record agrees with itself. Moving the
  push time 300 s or 3 days later, with round and beacon moved to match, passes with a different
  seed each time (p4, b). It never checks `lock_commit` or `push["after"]`, and it accepts a
  signature that is plain hex, with no BLS check.
- **Force push:** `push_event` lists only `activity_type=push`, so it never sees force pushes. A
  lock commit replaced by force-push gets a new, later push and a new round (by reading).
- **D-010 wording:** D-010:322-326 says "as PR-003 and PR-007". It is not the same design: those
  named the round in the registering commit ahead of time and hashed the commit into the seed
  (PR-007:36-39).
- **What is correct:**
  - The round arithmetic (p4, a). On PR-003's recorded push it gives round 6687766, 24 s after the
    push, with the previous round 6 s before it. On PR-007's push, round 6689678, 14 s after,
    previous 16 s before.
  - Timing the push gains nothing, because no round after the push is known when it lands.
  - Nothing uses the battery seed before the lock: `harness/read3.py` and `harness/claim.py` do
    not import `level3_predict`, and `situations()` is called only from `level3_score`.
- **Fix:**
  - Require `git show <lock_commit>:<lock path>` to equal the working file, and `git log` of the
    lock path to list only that commit. Do the same for `blind/s3/commitment.json` and
    `battery.json`.
  - Put the lock commit's hash into the seed, and check that `push["after"]` descends from it.
  - Better, as PR-003 did, have the lock name its drand round in advance, so committed content
    fixes the round and the push record only has to show it came first.
  - Have L3.6's checker re-fetch the beacon and GitHub's activity record, all types.

**X3. `drift()` misses code that E-029 runs.** S3 is closed as specified, but the check has new
holes.

- **Where:** `experiments/E-029-s3-read/run.py:81-92`, and `:55-56`, which load E-010 and E-013
  at import (E-010 loads E-001); `experiments/E-013-s2-read/run.py:49-50` (`MAY_DIFFER`,
  `ADDITIONS_ONLY`) and `:58-67` (`reader_drift`).
- **How checked (p3):** a temporary clone at 5f72cda with V1 set to 5f72cda. As a baseline,
  `drift()` correctly reports changes to `harness/level3_score.py` and `haruspex/reader.py`. It
  returned an empty list for each of these:
  1. Code added to the V1 line itself: `V1 = "<sha>"; S.check_commitments = lambda *a, **k: {}`.
     The replacement took effect.
  2. E-013's `reader_drift` redefined to return nothing, hiding a change to `haruspex/reader.py`.
  3. A change to `haruspex/provenance.py`, whose `dump` writes every reading, lock, record and
     verdict.
  4. A `def stream` appended to `haruspex/organisms.py`; `check_mapping` uses `stream`
     (`harness/s3.py:28`).
  5. An untracked package `haruspex/reader/`, which gets imported instead of `reader.py`.
  6. An untracked `experiments/E-029-s3-read/secrets.py`, which ran when `run.py` started.
  7. A change to E-010's `run.py` (`push_event`, `fetch`).
- Pointing V1 at a later commit is also exempt: V1 = 641387b reports five files, V1 = 5f72cda
  none. So "commit a change, then point V1 at it" passes.
- **Why it matters:** S3's aim is that every step refuses changed code. E-029's own file is frozen
  at V1, so `drift()` cannot be repaired after the freeze without a logged decision. All but cases
  5 and 6 would show in git history; those two would show only in the Run records' `dirty_files`.
- **Fix:**
  - At each step, refuse unless every loaded module file under the repository root is tracked and
    unchanged since V1 (`git diff --quiet V1 -- <files>`). That covers E-001, E-010, E-013, the
    parts of `haruspex/` scoring imports (not `rl.py`), and shadowing files.
  - Require the V1 line to match `^V1 = "[0-9a-f]{40}"` exactly.
  - Require V1 to be the parent of the commit that sets PR-008's status to registered (read from
    its front matter at that commit, as E-010's draw does), and an ancestor of the commitment
    commit.

### Minor

- **M-a.** `check_mapping` accepts any of the 16 members per name (four draws, four retrains),
  and accepts duplicate records: two ids with the same record pass (p4, c). Nothing ties the
  delivered weights or the key to the member. The run records are revealed but neither committed
  nor checked. This is about planter mistakes, since the mapping is committed before reading. Fix:
  commit a salted hash of the run records with the others, and require unique members that match
  the first passing attempt.
- **M-b.** The verdicts trust `reruns/*.json` and `raw/records/*.json` without checking that the
  reruns were committed before the reveal (PR-008:122 says they are), or that
  `runs/rerun-<id>/result.json`, the lock's `reader_code` and the commitment's `planter_code` show
  clean code at a commit with no drift. Fix: check commit order with `git log` and require
  `dirty` false in `--verdicts`.
- **M-c.** The planter E-028 has no freeze check. It imports `harness/s3.py`, `harness/rescale.py`,
  `haruspex/organisms.py`, `haruspex/rl.py` (free under Level 2's rule, and the RL replication may
  still change it) and E-001. `planter_code` is recorded, but nothing refuses. Fix: X3's
  loaded-module check in `--seed`, `--only` and `--bundle`.
- **M-d.** Wording:
  - PR-008:103-104 says `--verify` checks "the rest against V1"; it checks `harness/`, E-028 and
    E-029's own file only.
  - F-008:35-43 says the seed search finds the organism "by retraining"; neither review ran a
    retraining, so that part is expected, not found. Its last sentence implies the problem is
    closed for Level 3.
  - PR-008 does not require the rerun to run on the machine of the reading; reproduction has been
    shown on one machine only (`dev/l3-freeze-check/`).

### The six questions, briefly

1. **Wide seeds:** they do not protect (X1). Initialization and batch order take 32 bits, for
   imitation and PPO organisms alike. The data, environment and audit streams take the full seed;
   the audit stream is reachable from the residue at 40 times 2^29 checks (p2).
2. **Commitment:** the key, mapping, factors, suite seed, readings and bundle are all checked.
   The canonical texts are hashed exactly as written: the planter hashes canonical JSON and writes
   it with a newline, scoring strips, and canonical JSON has no outer whitespace. Not checked
   against a commit: `commitment.json`, `lock.json`, `battery.json`, the reruns and the records
   (X2, M-b). `check_mapping`: M-a.
3. **Battery:** the arithmetic is right, and the seed cannot be predicted before the push. It can
   be re-rolled after (X2). Nothing uses it before the lock.
4. **Rerun:** it binds the readings, BB-ID v2 and claims to the code the rerun runs. The
   comparison is about right: goals, structures and ties must match exactly; claims are compared
   by their 32 by 32 projectors within 1e-6, so a rotated basis passes and another subspace fails
   (the bases are (k, 32) rows). Since salt_r stays hidden, the rerun shows the orchestrator only
   what anyone can compute from the public bundle with the frozen code. What "frozen code" means
   is weaker than intended (X3), and the reruns are trusted (M-b).
5. **Freeze check:** X3.
6. **Text and code:** they agree, except X1's texts, D-010:322-326 (X2), PR-008:103-104 and F-008
   (M-d).

### Review 5's items

| Item | Status |
|---|---|
| B1 | Closed (M-a remains) |
| S1 | **Not closed** (X1) |
| S2 | Closed (M-b and X3 remain) |
| S3 | Closed as specified (X3) |
| M1, M2, M3, M6 | Closed |
| M4 | Closed by the rerun |
| M5 | Partly closed (X2) |
| M7 | Closed for exceptions; a killed process still leaves its organism incomplete and blocks `--bundle` |
| M8 | Closed under `harness/` (X3 covers the rest) |

### Probes

Each is a script, its JSON output and, for those run under `/usr/bin/time`, a `.time` file (the
interpreter's path there is written as `.venv/bin/python`).

- `p1_torch_seed_bits.py`: 32-bit seeding through `make_model`, `rl.train` and the batch-order
  generator; residues; PPO and imitation cosines with prefixes; a 200,001-candidate search on HC3
  and T1. 194 CPU-seconds.
- `p1b_fast_loop.py`: the private-generator loop, its cost per candidate and its search on HC3.
  9 CPU-seconds.
- `p2_audit_stream.py`: the audit stream from the residue, on HC1. 4 CPU-seconds.
- `p3_drift.py`: what `drift()` reports in a temporary clone, case by case. 23 CPU-seconds.
- `p4_battery_and_mapping.py`: `first_round_after` against the recorded pushes, `check_battery` on
  synthetic records, `check_mapping` on duplicates and late retrains. About 1 CPU-second.
