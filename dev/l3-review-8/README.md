# Eighth review of Level 3: draft 10 (2026-12-02)

A fresh session checked, at fb24e27 on branch `l3-draft5` (draft 10), whether draft 10 closes the
seventh review's items (`dev/l3-review-7/`: Y1 to Y6, M1 to M7) and whether what it adds opens new
holes. The new parts are: the battery round taken from GitHub's activity record of
`refs/heads/main`; the freeze's content comparison and its compiled-from-source check; run records
checked by the hashes of the files each step loaded; the fixed commit order of reruns, reveal and
scores; `public_checks` at the verdicts; and the key recomputed on the delivered weights. It opened
nothing under the checkout's `blind/`, no other worktree's files, and changed no tracked file. Its four probes are
the scripts and outputs in this folder. p1 and p2 work in temporary repositories (p1 with a local
bare repository as origin and fakes for GitHub and the relays, p2 in a sparse clone at fb24e27 with a
registering commit), deleted when they finish. p3 reads this repository's public record on GitHub
(about six unauthenticated requests). It also ran the four Level 3 test files (see the end).

## The report

**Verdict: not ready to freeze.** Draft 10 closes Y4, closes the four cases of Y2 that the seventh
review built, and closes Y5, Y6's missing re-fetch and most of the minor items. It does not close Y1:
git's default history simplification lets a second commit of `lock.json` reach main through an
ordinary merge, which is a fast-forward of main and so passes every rule of GitHub's record. Whoever
pushes can then draw a new battery seed every hour, with every check true. The same mechanism hides a
committed battery, a first reveal and a second registration. Everything below is in files the
freeze covers, so it has to change before V1 or be accepted as it is.

### Blocking

**Z1. A second lock reaches main by an ordinary merge, unseen: the battery seed can be re-rolled
every hour.** Y1 is not closed.

- **Where:** `experiments/E-029-s3-read/run.py:111-118` (`committed`: `git log --format=%H -- path`,
  exactly one commit), used for the lock at `:240` (the lock commit that enters the seed, `:272`)
  and for the commitment, battery and reveal at `:297-299`; `harness/level3_score.py:179-180`
  (`battery_seed` hashes that commit); `harness/freeze.py:115`, `:128` and `:137` (the registration's
  commit lists, the same `git log`). Texts: PR-008:147-151 ("a second lock on main is either a second
  commit of `lock.json` in the checkout or a rewrite of main in GitHub's record ... the lock cannot
  change once they are known"), ladder:310-315, D-010:409-410, and E-029's own docstring
  (`experiments/E-029-s3-read/run.py:15-17`, "no second lock and no rewrite can reach it unseen").
- **The mechanism:** with a path, `git log` follows only one parent of a merge that is TREESAME to
  it for that path, and never shows the other side's commits. Make a new commit of `lock.json` on a
  branch from the commitment, merge main into that branch (so the new commit's side is the first
  parent) and push the merge to main. It is a fast-forward, GitHub records it as a `push`, and
  `committed(LOCK)` now returns the new commit: the old lock commit is still in main's history, but
  `git log -- e029/lock.json` no longer lists it.
- **How checked (p1):** the real E-029 module (`battery()`, `record_checks(scored=True)`,
  `public_checks`) against a temporary repository whose origin is a local bare repository; only
  GitHub's activity list and the relays are fakes, written as each push lands.
  - A: the honest lock and five re-rolls, each a new commit of the same `lock.json` merged as above
    two hours after the last. All six candidates pass `battery()`, `check_battery` and every
    `record_checks(scored=True)` item, with six different seeds and six different sets of Part A
    situations, and the same readings commitment. `git log -- e029/lock.json` lists one commit at
    every candidate; `git log --full-history --no-merges` lists 1 to 6.
  - B: the same with a different `lock.json` (a new salt_r, so a new readings commitment): it
    passes. A re-lock, not only a re-roll.
  - C: an honest battery drawn, committed and pushed; the re-roll merge drops `battery.json`. The
    first battery is hidden (`committed(battery.json)` is `None`), a new one is drawn and every
    record check passes.
  - H: the reveal pushed before any rerun; reruns written afterwards on a branch from the battery,
    the reveal committed again there, main merged in. Every record check passes, and the reveal
    the checks see is the second.
  - F: `freeze.registration` on a copy of the real `harness/freeze.py` and PR-008: V1 registered by
    its child; a side branch from V1 changes `harness/s3.py`, sets `V1` to that commit and registers
    it; main is merged in with that side first. `registration(Y)` returns no problem,
    `registering_commit(Y)` is the second registration, and the `-G` search finds one commit that
    sets `V1` (two with `--full-history`). M3 is not closed against a merge.
- **Why it matters:**
  - The orchestrator alone can do it. The seed is computable from public data (the readings
    commitment, the lock commit and the round's randomness), so a rejected seed leaves no
    `battery.json` behind; each re-roll costs one merge and an hour. The record that results is
    ordinary: forward pushes and merges, exactly what PR-008:30-32 asks for.
  - B shows that the lock itself can be replaced, and H that the reveal can be. Nothing orders a
    re-lock before the first reveal, so with a rerun written by hand (m4) the record could pass
    with readings chosen after the key was public (not probed as one case).
  - Nobody running the frozen code would see it: a fresh clone gives the same `git log`.
- **Fix:**
  - Define the lock by GitHub's record rather than by `git log`: the lock is `e029/lock.json` as it
    stands at the `after` of the first update of main whose tree holds it; every later update's
    `after` must hold the same blob (`git rev-parse <after>:e029/lock.json`). The round follows
    that update's timestamp, and the seed takes that update's `after` (or no commit at all) instead
    of `committed(LOCK)`. A second commit of the same file then changes nothing, and a different one
    is refused. Do the same for `battery.json` and `commitment.json`.
  - In `committed()`, require exactly one commit in `git log --full-history --no-merges -- path`, and
    that every commit `git log --full-history -- path` lists holds that commit's blob (a merge may
    bring the file, never drop or change it). Use the same in `freeze.registration` (`:115`, `:128`)
    and `registering_commit` (`:137`). Plain `--full-history` is not enough: it lists an honest merge
    of a branch that added the file as a second commit (p1 G: 1, 2 and 1 commits by the three forms).
  - Add p1's cases A, B, C, F and H to the tests, and G as a case that must pass.

### Should fix before the freeze

**Z2. The repository is whatever `origin` names, and `battery.json` does not record it.**

- **Where:** `experiments/E-029-s3-read/run.py:194-200` (`github_activity` reads the repository
  from `git remote get-url origin` at every call), `:203-206`, `:257-275` (the fields of
  `battery.json`), `:331-344` (`public_checks`, the same origin). Texts: PR-008:139-156 and
  ladder:384-393 say "GitHub's record of main" and name no repository.
- **How checked:** p1 D: with origin set to a second bare repository whose record is one creation
  that carries everything, the lock included, `battery()` draws and every record check passes;
  `battery.json`'s fields name no repository; `public_checks` passes with that origin and fails
  (`github_holds_the_recorded_main`) only when origin is set back. p3: the real record can be
  fetched by the repository's numeric id (`/repositories/{id}/activity` returns the same 110
  updates as by name).
- **Why it matters:** a record that begins at a creation and only moves forward is what a deleted
  and recreated repository, or a new one, shows. Each recreation is a new round. The second checker
  catches a separate repository only if it fetches the canonical one; it cannot catch a recreated
  one under the same name.
- **Fix:** freeze the repository's numeric id in the code, fetch `/repositories/{id}/activity`,
  record the id in `battery.json`, and check it in `check_battery` and `public_checks`. Name the
  repository in PR-008 and L3.6.

**Z3. Planted files still run before the frozen code.** Y2 is closed for its four cases, not for the
mechanism.

- **Where:** `harness/freeze.py:92-99` (`from_source` reads `__cached__`, which a module sets for
  itself) and `:72-74` (a module whose `__file__` is missing or not absolute is skipped);
  `experiments/E-029-s3-read/run.py:33-48` and `experiments/E-028-s3-plant/run.py:41-58` (standard
  modules imported while the script's own folder is `sys.path[0]`, before the bytecode directory is
  set), `:50` and `:60` (the repository put first on `sys.path`). Texts: `harness/freeze.py:7-9`
  ("never from bytecode found on disk"), PR-008:26-28, D-010:417-419.
- **How checked (p2):** a sparse clone at fb24e27 with a registering commit; the real command-line
  steps E-029 `--verify` and E-028 `--seed`, and a planter run record made as E-028's steps make theirs (its code version and the hashes of
  what the planter loaded).

  | Case (all ignored by git: `*.pyc`) | Planted code ran | `freeze.problems` | `dirty` | `code_problems` of the record |
  |---|---|---|---|---|
  | `harness/s3/__init__.pyc`, which runs `harness/s3.py`'s source plus a line, then sets its `__file__` to `harness/s3.py` and `__cached__` under the run's bytecode directory | yes, both steps | empty | false | empty |
  | the same without those two assignments | yes | refused | false | refused |
  | `json.pyc` in each step's folder, which puts the real `json` in its place in `sys.modules` | yes, both steps | empty | false | not exercised (the record script imports `json` itself first) |
  | Y2's four cases (bytecode in `__pycache__`, assume-unchanged, skip-worktree, a clean filter) | only where the source changed | empty where nothing ran, refused otherwise | | |

- **Why it matters:** Python's path finder takes a package directory before a module of the same
  name, and loads bytecode that has no source (CPython 3.13, `FileFinder.find_spec`). These are
  ordinary ignored files that Python prefers to the checked source, which is what the seventh
  review's Y2 was about, and draft 10's texts now say this cannot happen. A check that reads a
  module's own attributes after it ran cannot work: the planted module writes them.
- **Fix:**
  - Make the scripts' first statements `import sys` and the removal of the script's folder from
    `sys.path` (or refuse unless `sys.flags.safe_path`, and run with `python -P`), before any other
    import.
  - Before importing anything from the repository, scan the folders Python can import repository
    code from (the root, `harness/`, `haruspex/`, the experiment folders, and their subfolders) and
    refuse any file or folder outside `__pycache__/` that Python could import and that is not a
    tracked `.py` at V1: any name ending in a suffix of `importlib.machinery.all_suffixes()`
    (bytecode and extension modules too; extensions come first in the finder's order, not probed
    here), and any folder holding an `__init__` file. Or install a meta-path finder first that
    accepts only `SourceFileLoader` specs whose origin is a tracked `.py` at V1.
  - If this is not done, the texts must stop saying the code was compiled from source.

**Z4. Record problems surface only after the reveal, where none can be repaired.**

- **Where:** `harness/freeze.py:163` (`code_problems` refuses any record whose `dirty` is not
  false); `haruspex/provenance.py:20`, `:23-33`, `:59` (`dirty` counts any modified tracked file or
  untracked `.py` under `haruspex`, `harness`, `experiments`, `tests` and `tools`, read when a run
  starts); `experiments/E-028-s3-plant/run.py:226` and `experiments/E-029-s3-read/run.py:140`, `:366`
  (the loaded files are hashed from disk when the step ends); `experiments/E-029-s3-read/run.py:287-328`
  (`record_checks` runs only in `--score` and `--verdicts`). Text: PR-008:28-30 ("a later file that
  no step loads does not void a record").
- **How checked (p2, cases 5a and 5b):** with an untracked `tests/scratch.py`, or a local edit to
  `tools/check.py`, both steps pass their check and run, and a planter run record made then has
  `dirty: true` and `code_problems` `['dirty']`, although every file it loaded is V1's.
- **Why it matters:**
  - The planter's run records are secret until the reveal, and `record_checks` is first run by
    `--score`. One run started while another session had an untracked script in `tests/` or an
    edit in `tools/` (other sessions work in the same checkout) makes `code_clean_and_frozen` false,
    and scoring refuses for good: the suite, 150 to 220 CPU-hours, is lost after the reveal. The
    same holds for a checkout switched to another branch during a multi-hour run, since the hashes
    are read at its end.
  - The "committed once" rules have the same shape: a revealed file left out of the reveal commit,
    or a rerun committed without its run record, can never be repaired, because a second commit is
    refused and rewriting main is too. These commits are made by hand.
- **Fix:**
  - In `code_problems`, judge a record by the hashes of the files its step loaded and by those
    files at its commit, which already show any change to code that ran, and not by `dirty`. Hash
    the loaded files at the start of a step as well as at its end, and refuse if they differ.
  - Check each record as soon as it exists: `run_one` refuses to start on a dirty checkout,
    `--bundle` refuses unless every planter run record passes `code_problems` (an organism can then
    be trained again before the commitment), `--battery` checks the commitment's and lock's code,
    and `--rerun` its own.
  - Make these commits by code: a `--reveal` step that copies exactly the nine files, checks them
    against their salted hashes and commits them in one commit, and a `--rerun` that commits its
    output with its run record.

**Z5. The verdicts' public checks fail on staleness, and then say Level 3 is not claimed.**

- **Where:** `experiments/E-029-s3-read/run.py:331-344` (`public_checks` includes
  `now_main_record_ends_at_origin` and `now_checkout_holds_main`), `:384-386` (any false check
  prints "Level 3 is not claimed on this suite (PR-008)"); `experiments/E-010-s1test/run.py:62-65`,
  `:76-85` (a network error raises). Texts: PR-008:153-156, ladder:390-393 ("otherwise it fails").
- **How checked (p1 E):** on an honest, complete record, an unrelated push to main from another
  clone makes `now_checkout_holds_main` false; after pulling, a GitHub list one push behind makes
  `now_main_record_ends_at_origin` false.
- **Why it matters:** main moves often (status updates, other sessions). A check that means "pull
  and try again" is reported as a failure of Level 3, and the texts say a difference fails it. A
  relay or GitHub outage, or the shared box's unauthenticated GitHub quota, raises an exception, and
  neither text says what an unreachable source means.
- **Fix:** split `public_checks` into contradictions (a relay serves another beacon or chain
  information; GitHub's record no longer begins with the recorded one; the current record breaks a
  rule of main) and staleness (checkout behind, list behind, network errors), refuse on staleness
  with "try again", and write that split into PR-008 and L3.6.

### Minor

- **m1. A key that three factor draws all change stops the bundle half written.**
  `experiments/E-028-s3-plant/run.py:259-265` raises after writing some organisms' weights, and
  `:274-275` then refuses to run again because the bundle exists. PR-008:106-109 does not say what
  becomes of such an organism. Say it (a failed attempt, or more draws), and write the bundle to a
  temporary folder that is moved into place at the end. The thread count is not a cause: p4 found
  the policy's probabilities identical bit for bit under 1, 4, 8 and 16 threads, for two pilots,
  trained and delivered, in batches of 2,000 and of 1, while the rescaling moves them by up to
  1.8e-6.
- **m2. A run record decides which files it is checked on.** `harness/freeze.py:167-177` checks
  only the files `ran` lists and needs only `harness/freeze.py` among them, so a record listing one
  file passes; and `:72-74` lets a module drop out of the freeze check by removing its own
  `__file__` (reading; Z3 is the probe). Require each step's record to list at least its script and
  the modules the step imports at the top.
- **m3. E-029's git calls honor replace refs and grafts.** `experiments/E-029-s3-read/run.py:88-93`
  run git without `GIT_NO_REPLACE_OBJECTS` and without the grafts check that `harness/freeze.py:31-32`
  and `:107-108` have, so `committed`, `carries` and `main_only_moved_forward` see a local
  replacement. Not probed; a fresh clone sees the true history. Use freeze's settings.
- **m4. Only the orchestrator reruns the reading.** The rerun is the only check that the locked
  readings are the frozen procedure's output (PR-008:157-161, :198-201), and its outputs and run
  records are written by the session whose record it checks. L3.6 does not rerun the reading
  (ladder:384-389). Have the second checker rerun `harness/read3.py` on every organism from a fresh
  clone (about 80 CPU-minutes) and compare with the revealed readings.
- **m5. The activity list's retention and lag are not documented.** I found no statement of either.
  This repository's record is complete today (p3: 110 updates from its creation, all forward pushes
  on `refs/heads/main`, ids in time order, ending at `origin/main`), but the repository is under two
  days old. Add retention to PR-008:228-230.
- **m6. The planter's choices are not verifiable.** The anonymous ids, the audit order and the factor
  draws come from the planter's own randomness, and the claim's states (ladder:282-284) and Part B's
  pair order and scenes (ladder:345-347, PR-008:213-215) are seeded from the id and the bundle's
  order. A planter that ran the frozen reader could search them. PR-008:213-215 lists what the
  reading session can see, not what the planter can choose. List it with PR-005's weaknesses.
- **m7. The machine for scoring is not fixed.** `key_is_the_delivered_organisms`
  (`harness/level3_score.py:375`) compares AK-v1.2 on the delivered weights with the committed key
  exactly, as the rerun compares readings, and Level 3 is not claimed if one differs
  (PR-008:198-201). PR-008:157-158 fixes the rerun's machine and says reproduction has been shown on
  one machine only; it fixes nothing for scoring. p4 shows that the thread count does not matter on
  this machine, not that another CPU gives the same bits. Run scoring on the planter's machine, and
  say so.
- **m8. Texts.** PR-008:6 names the ladder's Level 3 as draft 9; the ladder is at draft 10
  (ladder:157). D-010:444-445 has a broken sentence ("(M6). end-to-end test"). If Z1, Z3 and Z4 are
  not fixed as above, these say more than the code does: PR-008:26-28, :28-30, :147-151;
  ladder:310-315; D-010:409-410, :417-419; `harness/freeze.py:7-9`;
  `experiments/E-029-s3-read/run.py:15-17`.

### The seventh review's items

| Item | Status | Evidence |
|---|---|---|
| Y1 | **Not closed** (Z1, Z2). Branch pushes and force pushes are refused, but a merge brings a second lock | p1 A, B, D |
| Y2 | Its four cases closed; the mechanism is not (Z3) | p2 cases 1, 3, 4 |
| Y3 | Closed for the record as written, except through Z1's merge | p1 H; `tests/test_e029_suite.py:315-349` |
| Y4 | Closed: the lock names no round (`experiments/E-029-s3-read/run.py:181-190`), the round follows the push | reading, p1 |
| Y5 | Closed for later commits (`harness/freeze.py:158-177`); `dirty` still voids records over files no step loads (Z4) | p2 cases 0, 5 |
| Y6 | Closed: `--verdicts` fetches both relays and GitHub again; but the repository is origin's (Z2) and staleness counts as failure (Z5); the BLS signature is still not verified (listed) | p1 D, E |
| M1 | Closed in the text (PR-008:86-88, :220-223) | reading |
| M2 | Closed (`harness/level3_predict.py:8-9`, `harness/s3.py:11-15`) | reading |
| M3 | Closed on one line of history, not through a merge (Z1) | p1 F |
| M4 | Closed (`experiments/E-029-s3-read/run.py:300`, `:315`), within Z1 | reading |
| M5 | Closed as far as it can be; the remainder is in PR-008:224-227 | p4, reading |
| M6 | Closed in the text (PR-008:30-32); a merge is what Z1 uses | reading |
| M7 | Closed: the suite test runs the real freeze, code and record checks; it has no merge case | the test run below |

### What was checked and found sound

- The content comparison: `frozen` and `blob` (`harness/freeze.py:39-55`) read V1's objects with
  replace refs off; assume-unchanged, skip-worktree and a clean filter are refused, and bytecode in
  `__pycache__` is never used (p2, case 4).
- A clean registration and the honest steps pass, and a planter run record made at the registering
  commit is accepted (p2, case 0: 20 files loaded).
- GitHub's record of this repository meets draft 10's rules today, through E-029's own functions,
  as D-010 says (p3), and it can be fetched by the repository's numeric id.
- The battery round arithmetic, the chain checks and `check_battery` agree with PR-008 (reading,
  and p1's honest case).
- `public_checks` catches a changed beacon and a changed GitHub record (the suite test's
  `test_the_verdicts_fetch_the_public_record_again`), and the recorded prefix rule held in p1 E.
- `delivered_key` uses the member's own key stream, and the redraw in `deliver` compares canonical
  JSON of the delivered and trained keys. The thread count does not change what AK-v1.2 sees (p4).
- `runs_hold`, `check_mapping` and `check_attempts` are sound with respect to their inputs, as the
  seventh review found.

### Probes

Each is a script with its JSON output and a `.time` file (`/usr/bin/time -v`). In the `.time` files
the interpreter is written as `.venv/bin/python` and the pool wrapper as `heavy`.

- `p1_merge_order.py`: Z1, Z2, Z5 and Y3, using the real E-029 module on synthetic records with fake
  GitHub and relays. 11 CPU-seconds, run directly (about 60 over its six runs while it was built).
- `p2_freeze_shadow.py`: Z3, Z4 and Y2, using the real command-line steps in a temporary sparse
  clone. 164 CPU-seconds through the pool.
- `p3_github_record.py`: the real record of this repository, read-only. 7 CPU-seconds.
- `p4_threads.py`: thread count and the delivered network's outputs (m1, M5). 610 CPU-seconds
  through the pool.
- The four Level 3 test files (`tests/test_harness_freeze.py`, `tests/test_e028_planter.py`,
  `tests/test_harness_s3.py`, `tests/test_e029_suite.py`) at fb24e27: 61 passed, in 26.5 minutes
  through the pool with bytecode writing and pytest's cache off (`tests.txt`, `tests.time`).
  1,903 CPU-seconds. They pass because none of them builds a merge (Z1), a shadowing file (Z3) or
  a dirty run record (Z4).

Total CPU, the probes as built and run, the test run and the GitHub reads: about 46 CPU-minutes.
