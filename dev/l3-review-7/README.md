# Seventh review of Level 3: draft 9's fixes (2026-12-02)

A fresh session checked, at 11c6375 on branch `l3-draft5` (draft 9; its parent 99f3bff is draft 8 as
merged), whether draft 9 closes the sixth review's items (`dev/l3-review-6/`: X1 to X3, M-a to M-d)
and whether what it adds opens new holes: `harness/freeze.py`, E-028's `init_weights` and
`train_entry`, E-029's `battery`, `push_event`, `committed` and `record_checks`, and
`s3.check_attempts` and `check_mapping`. It opened nothing under `blind/`, no E-020 key and no other
worktree's files, and changed no tracked file. Its four probes are the scripts and outputs in this
folder. p1 worked in a temporary sparse clone and p2 in a temporary repository, both deleted when
they finished. It did not run `tests/test_e029_suite.py`; where this report leans on that suite, it
takes the author's word that it passes at 11c6375.

## The report

**Verdict: not ready to freeze.** Draft 9 closes X1 for the delivered weights, closes the seven
`drift()` evasions of X3, and closes M-c and M-d. It does not close X2: once the beacon is public,
whoever pushes can still choose among battery seeds. They do not need to touch `lock.json`, and they
leave nothing that the planned checks, the second checker's re-fetch included, look at. The record
and freeze checks have more holes, and two traps that would fail an honest run. Everything below is
in files the freeze covers, so it has to change before V1 or be accepted as it is.

### Blocking

**Y1. The battery seed can be chosen after the round: any lock commit pushed anywhere before it is
accepted.** X2 is not closed.

- **Where:** `experiments/E-029-s3-read/run.py:185-196` (`push_event`: any ref, any update, the
  earliest whose range holds the commit), `:199-238` (`battery`), `:263`
  (`push_carries_the_lock_commit`); `harness/level3_score.py:171-172` (`battery_seed` hashes the lock
  commit), `:175-190` (`check_battery`). Texts: PR-008:131-133 ("the lock cannot change once they
  are known"), ladder:300-303, D-010:365-372.
- **How checked (p2, A and B):** the real E-029 module against a temporary repository whose origin
  is a local bare repository, with GitHub's activity list and the relays replaced by fakes.
  - A: twenty commits of the same `lock.json` (they differ only in their messages), each pushed
    to its own branch before the round the lock names. After the round, `main` is set to any one of
    them. All twenty pass `battery()`, `check_battery` and every `record_checks(scored=True)` item,
    with twenty different battery seeds and twenty different sets of situations.
  - B: five takes force-pushed to `main` before the round, and a force push back to take 2 after
    it. `push_event` picks take 2's own push, which came before the round, and everything passes.
  - D (third case): a lock pushed after its round is refused, and a second lock commit on top is
    refused. But the same lock with history rewritten (a force push) before a new round is accepted.
- **Why it matters:**
  - The lock commit enters the seed, and its hash is free: a message or a timestamp changes it.
    `lock.json` can also name different rounds if written at different times. Whoever pushes can
    therefore push N candidates before the round and keep the best once the randomness is out.
    Branch pushes to many refs take one `git push`, so N can be thousands. No salt_r is needed.
  - Every item in the record is genuine. GitHub's record does show the kept lock commit pushed
    before its round, so the second checker's re-fetch (PR-008:135-136) confirms it.
  - Part A's outcome for a candidate seed needs only the bundle, the frozen code and, for which
    situations are scored, the key or a proxy for it (the reading itself). The orchestrator can
    rank candidates without the key; the planter can rank them exactly. The gain is bounded by how
    much Part A moves between seeds (per organism, up to about 0.03 from randomness alone,
    ladder:379-380), so it decides only a verdict near a threshold. But PR-008, the ladder and
    D-010 all say nobody can choose, and draft 9 adopted this design to make that true.
  - It also contradicts PR-008:132-133: a lock pushed late does not end the suite. Rewriting
    history gets a new round.
- **Fix (one of):**
  - Make the lock unique by GitHub's record of the default branch. `push_event` considers only
    `refs/heads/main`. `--battery` and `record_checks` refuse if, between the commitment's push and
    the draw, that branch had any update other than a fast-forward, or if any update on any ref
    carried another commit that adds `lock.json`. The second checker re-checks the same on GitHub.
  - Or take every free input out of the seed: drop the lock commit, derive salt_r from public data
    (the readings are reproducible by anyone with the frozen code, so salt_r hides nothing the
    rerun does not reveal), and fix the round in advance, in a commit that is itself unique by the
    rule above.
  - A test: push two lock commits to two branches before the round, and require the second
    draw to be refused.

### Should fix before the freeze

**Y2. The freeze check and the run records' `dirty` flag trust git's view of the working tree.** A
planted bytecode file or an `assume-unchanged` flag runs changed code past both.

- **Where:** `harness/freeze.py:112` (`git diff --name-only V1 -- <loaded files>`), `:35-57`
  (`loaded` reads each module's `__file__`, the source, not what was executed);
  `haruspex/provenance.py:23-33` (`code_version`, `git status`).
- **How checked (p1):** a temporary sparse clone at 11c6375 with a registering commit as PR-008
  says. The real command-line steps were run: E-029 `--verify` and E-028 `--seed`. The planted
  code printed a line when it ran.

  | Case | Planted code ran | `freeze.problems` | `dirty` |
  |---|---|---|---|
  | `harness/__pycache__/s3.cpython-313.pyc` compiled from changed source, header with the tracked file's mtime and size | yes, in both steps | empty | false |
  | `git update-index --assume-unchanged harness/s3.py`, then edit | yes | empty | false |
  | a clean filter in `.git/info/attributes` that returns the original | yes | empty | true |
  | `--skip-worktree`, then edit | yes | refused | true |
- **Why it matters:** `__pycache__/` and `*.pyc` are ignored (`.gitignore`), so the bytecode case
  leaves nothing in git, in `dirty_files` or in the committed record. PR-008's known weakness
  (PR-008:194-196) covers code that runs before a check. This is different: it is an ordinary file
  that Python prefers to the checked source, and the check never looks at it.
- **Fix:**
  - At the top of each `run.py`, before any repository import, delete the repository's
    `__pycache__` directories, or point `sys.pycache_prefix` at a fresh directory. Python then never
    reads bytecode that was not compiled from the checked sources in this run. The script itself is
    always compiled from source.
  - In `problems()`, compare content directly: `git hash-object --no-filters <file>` against
    `git --no-replace-objects rev-parse V1:<file>`. Index flags, filters and replace refs then do
    not matter.
  - Record the loaded files' hashes in each run record, so that `code_problems` checks what ran
    rather than `dirty`.

**Y3. The record checks do not fix the order or content they describe.** M-b is only partly closed.

- **Where:** `experiments/E-029-s3-read/run.py:252` (the reveal is `revealed/key.json`'s commit
  only), `:254-255` (run records read from the working tree, never checked as committed), `:255`
  (`codes` holds the commitment's `planter_code` and the lock's `reader_code`, not the planter's
  training runs or the reader's reading runs). PR-008:139-141 and :152-156 say the reruns and their
  run records are committed after the lock and before the reveal, and that the planter's code is
  clean.
- **How checked (p2, C):** after the battery, `revealed/readings.json` and `salt_r.hex` were
  committed first. Then the reruns were written by copying the revealed readings, then `key.json`
  and the rest were revealed, then the scores. The rerun run records were written after the reveal
  and never committed. Every `record_checks(scored=True)` item is true, and `reproduction()`
  reports every rerun as reproduced.
- **Why it matters:**
  - The rerun is the only check that the locked readings are the frozen procedure's output
    (PR-008:170-172). Its order check is what shows it was done blind, and that check can be passed
    with a copy.
  - A planter run that trained with changed code is not in the checked record. For example, with
    `init_weights` bypassed, X1 reopens. Only the bundling step's code is checked.
- **Fix:**
  - Require every file in `REVEALED_FILES` to be committed once, all in one commit, with every
    rerun an ancestor of it.
  - Require `runs/rerun-<id>/result.json` in the reruns' commit and `runs/score-<id>/result.json`
    in the records' commit, each committed once.
  - Reveal the planter's `runs/<name>/result.json` at a fixed path and add their `code` to `codes`.

**Y4. One hour from writing the lock to pushing it, or the suite is lost.**

- **Where:** `experiments/E-029-s3-read/run.py:76` (`LOCK_LEAD = 3600`), `:170`; PR-008:123-125,
  :132-133.
- **How checked (p2, D):** a lock pushed 5 s after its round is refused, and so is a second lock
  commit on top. Only rewriting history, which is Y1's hole, gets past.
- **Why it matters:** the reader writes the lock in its own session, and the orchestrator commits
  and pushes it in another. A gap of more than an hour between them is ordinary: a session ends, a
  pool queue, a night. By PR-008 it costs the whole suite, 150 to 220 CPU-hours of planting. The
  test replaces `LOCK_LEAD` with -3600 and `push_event` with a fake
  (`tests/test_e029_suite.py:99-100`), so nothing has run the real timing.
- **Fix:** a lead of a day or more costs nothing, because nothing is waiting on the battery. Or have
  the session that writes the lock also push it. Once Y1's uniqueness rule is in place, also write
  down what happens to a late lock.

**Y5. A step can pass the freeze check and still leave a run record that scoring refuses.**

- **Where:** `harness/freeze.py:24` (`CODE`: every `.py` under `harness/`, `haruspex/` and five
  experiment folders) used by `code_problems` (`:127`), against `problems()`, which checks only the
  files the step loaded (`:108-115`). E-029 loads 23 files and not `haruspex/rl.py`; E-028 loads 14
  (p1, case 8).
- **How checked (p1, cases 6 and 7):** with a new module `harness/later.py` committed after V1,
  both steps run, but `code_problems` refuses a run record made at that commit. With a comment
  added to `haruspex/rl.py`, E-028 refuses, as intended. E-029 runs, and its records would then be
  refused.
- **Why it matters:** after V1, any `.py` change under `harness/` or `haruspex/` on the line where the
  reruns and scores run makes every later record unusable. That includes a new tool or a Level 4
  module. The steps give no warning, and the failure shows only at `--score`, after the lock and
  the reveal. The reruns must come after the lock, so they cannot move to an older commit.
- **Fix:** have `problems()` check the same set as `code_problems`, every tracked `.py` under `CODE`,
  so that a step refuses at once. Or narrow `code_problems` to the files each run record lists
  (see Y2). Write the rule into PR-008 either way.

**Y6. Nothing in the frozen code compares `battery.json` with the public beacon or GitHub's record.**

- **Where:** `harness/level3_score.py:175-190`. `relays_agreed` is the booleans `battery()` wrote
  into the file itself. The signature is not verified, only that the randomness is its SHA-256. The
  push record is taken as written. PR-008:134-136 leaves the re-fetch to the second checker, but
  the ladder's L3.6 (ladder:372-380) does not include it, and neither text says what a mismatch
  means.
- **Why it matters:** a `battery.json` written by hand, with any signature and its SHA-256 as the
  randomness, passes every check in the code, and the seed is then free. The test's own fake beacon
  shows this (`tests/test_e029_suite.py:73-78`): any signature passes.
- **Fix:** have `--verdicts` re-fetch the round from both relays and the activity record, and
  refuse on any difference. Write into PR-008 and L3.6 that a mismatch fails Level 3. Both relays
  are live and serve this chain's info and rounds byte for byte the same today (checked with two
  fetches of each).

### Minor

- **M1. The PPO value network's initialization is still 32-bit.** `rl.train` builds `ValueNet()`
  after `torch.manual_seed(seed + 1)` (`haruspex/rl.py:107-108`), not through `make_model`. p3
  confirms that `seed + 1` and its residue give the same value network. It is not delivered and
  only shapes training, like batch order. But PR-008:76 says "every attempt's initial weights", and
  the known weaknesses (PR-008:191-193) leave it out.
- **M2. Stale docstrings in frozen files.**
  - `harness/level3_predict.py:7-9` still says the planter draws the battery seed from
    operating-system randomness and commits its hash.
  - `harness/s3.py:11-15` presents the 2^59 range as the protection.
  - Both are frozen at V1, so they cannot be corrected afterwards.
- **M3. A second registration passes (p1, case 4).** One commit changed `harness/s3.py`, put
  `V1 = None` back and set PR-008 back to draft. The next commit registered it. Both steps passed,
  with three V1-line changes in the file's history. After the commitment, `record_checks` would
  refuse it, because the commitment must descend from V1. Before the commitment, only the history
  shows it. Fix: require `git log -G'^V1 = "' -- harness/freeze.py` to list the registering commit
  alone.
- **M4.** `commitment_after_the_freeze` (`experiments/E-029-s3-read/run.py:260`) asks for V1 as an
  ancestor, not the registering commit. So a commitment on a sibling of the registration passes.
  Use `freeze.registering_commit`.
- **M5. M-a's remainder (p4).** A passing attempt recorded as failed, with the next retrain mapped
  instead, passes both `check_mapping` and `check_attempts`. `passes` is the planter's own claim,
  and nothing ties the key to the delivered weights. A fix that needs no more secrets: at
  scoring, recompute AK-v1.2 on the delivered weights with the member's seed, which the mapping
  gives once revealed, and require it to equal the key. The rescaling preserves the function, so
  this ties key, weights and member together.
- **M6. A rebase or squash merge after the commitment breaks the record (p2, E).** The lock commit's
  hash changes, and `battery_names_the_lock_commit` and `push_carries_the_lock_commit` fail. PR-008
  should say: merge, never rebase or squash, from the commitment on.
- **M7.** `tests/test_e029_suite.py:97-101` replaces `drift`, `code_problems`, `LOCK_LEAD` and
  `push_event`, so the end-to-end test never runs the push rule or the timing. That is why Y1, Y3
  and Y4 do not show there. A test with two pushed locks (Y1) and one with a reveal out of order
  (Y3) would.

### The sixth review's items

| Item | Status | Evidence |
|---|---|---|
| X1 | **Closed** for the delivered weights (M1 remains) | p3 |
| X2 | **Not closed** (Y1, Y6) | p2 A, B, D |
| X3 | **Closed** for its seven cases; new holes Y2, Y5, M3 | p1 |
| M-a | Partly closed (M5) | p4 |
| M-b | Partly closed (Y3) | p2 C |
| M-c | Closed (`refuse_drift` in `--seed`, `--only`, `--bundle`: `experiments/E-028-s3-plant/run.py:98,200,254`), within Y2's limits | p1 |
| M-d | Closed: PR-008:112-115 states what `--verify` checks; F-008:40-42 no longer says a retraining ran; PR-008:137-138 names the machine | reading |

**X1 in detail (p3).** Three S3 entries from a fixed suite seed were trained through the real
`train_entry`: an imitation organism, a PPO organism and a random initialization. Training was
shortened, which favors the search, since the first layer then keeps more of its initialization.
They were then delivered through `harness/rescale.py`. The table gives the delivered conv1's cosine
times sqrt(3,168).

| Organism | Against torch's initialization from the seed's 32-bit residue | Rank among 20,000 random residues | Against the S3 stream's initialization |
|---|---|---|---|
| imitation (61-bit seed) | 0.76 | 4,500 | 39.3 |
| PPO (54-bit seed) | 1.35 | 1,763 | 56.1 |
| random initialization | 1.73 | 855 | 56.3 |

- The null has mean 0.00 and SD 1.00. A 2^32 search therefore finds nothing, while the drawn
  initialization stays plainly visible and now needs the full seed.
- Every Conv2d and Linear weight and bias of `Policy(aux_cells=81)` lies within 1/sqrt(fan_in).
  Kolmogorov-Smirnov p-values against U(-b, b) run from 0.06 to 0.96, in the same range as torch's
  own draws.
- `train_entry` routes both trainers' `make_model` (`rl` imports it by name) and both phases
  through `init_weights`. Phase 2 starts from phase 1's weights.

### What was checked and found sound

- `init_weights` (`experiments/E-028-s3-plant/run.py:120-132`): the bound is PyTorch's default for
  Conv2d and Linear, and any other layer with parameters raises. Its use in `train_entry`
  (`:145-162`) is as described.
- `freeze.registration` (`harness/freeze.py:70-94`):
  - It requires the V1 line to be exactly `V1 = "<hash>"`, so code on that line (X3 case 1) is
    refused.
  - It requires the registering commit to be V1's child, to register PR-008, to touch only
    `freeze.py` and PR-008, and to be the only later commit to touch `freeze.py`.
  - A registration merged with `--no-ff` into a `main` that moved on passes (p1, case 5).
  - `skip-worktree` is caught (p1).
- `freeze.loaded`:
  - It finds the experiments loaded by path (E-001, E-010, E-013) through the modules that hold
    them.
  - Every file it lists lies within `CODE`.
  - The lazy imports in `haruspex/` (`behavior` and `level0` of `organisms`, `goals` of `env`)
    target modules both steps have already loaded when they check (p1, case 8).
  - A virtual environment inside the repository is left out.
- `committed`, and the order of commitment, lock and battery:
  - An edited or recommitted lock is refused (the suite test, and p2 D).
  - The round comes from the committed lock.
  - The round arithmetic and the chain checks are right.
- `check_mapping` and `check_attempts` (`harness/s3.py:132-178`) are sound with respect to their
  inputs. They refuse a name mapped twice, attempts out of order, a passing name left unmapped, and
  a drop before all sixteen attempts (p4 and `tests/test_harness_s3.py`).
- Texts against code: they agree except at PR-008:76, :131-133 and :139-141; ladder:300-303;
  D-010:365-372; and the two docstrings in M2 (Y1, Y3, Y4, Y6, M1, M2). F-008's new wording
  (F-008:37-47) is accurate.

### Probes

Each is a script with its JSON output and a `.time` file. In the `.time` files, the interpreter is
written as `.venv/bin/python` and the pool wrapper as `heavy`.

- `p1_freeze.py`: covers Y2, Y5, M3, the merge case and the files each step checks. It runs the
  real command-line steps in a temporary sparse clone. Run twice through the pool (the second time
  to list each step's files in its own interpreter): 50 CPU-seconds each.
- `p2_battery_record.py`: covers Y1, Y3, Y4 and M6, using the real E-029 module on a synthetic
  record with fake activity and beacon. 10 CPU-seconds, run directly.
- `p3_init.py`: covers X1 and M1. It trains three short organisms through `train_entry`, runs a
  20,000-residue null and the KS checks. 358 CPU-seconds through the pool.
- `p4_attempts.py`: covers M5, using `check_mapping` and `check_attempts` on synthetic records.
  2 CPU-seconds.

Total CPU, including a separate per-step file listing and the relay fetches: about 8 CPU-minutes.
