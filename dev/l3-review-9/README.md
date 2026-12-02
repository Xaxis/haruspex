# Ninth review of Level 3: draft 11 (2026-12-01)

A fresh session checked, at 23998f0 on branch `l3-draft5` (draft 11), whether draft 11 closes the
eighth review's items (`dev/l3-review-8/`: Z1 to Z5, m1 to m8) and whether what it adds opens new
holes. Draft 11 added these: "committed once" and the registration read from the whole history
(`freeze.history`, `adds`, `once`, `ever`, `registration`, `registering_commit`); the import guard
(`freeze.Guard`) and the steps' prologues; run records judged on the files their step loaded
(`code_problems` with `need`, `unchanged`); commits made by the steps themselves (`commit_files`);
the repository fixed by name and GitHub's id; `public_checks` split into "agrees" and "current";
and the bundle written to a temporary folder. This session opened nothing under `blind/`, touched no
other worktree and changed no tracked file. Its eight probes are the scripts and outputs in this
folder. Each one works in temporary clones of this branch (`git clone --shared`, with a local bare
repository as origin where it pushes) or reads public APIs. The clones are deleted when the probe
finishes. Local paths in the outputs are written as `<tmp>` or `<repo>`. It also ran the four
Level 3 test files (see the end).

## The report

**Verdict: not ready to freeze.**

Draft 11 closes Z1: no second lock, battery, reveal or registration reaches main unseen through a
merge, and an honest merge of the branch holding the lock passes. It closes Z2 and Z5's split, and
most minor items. One problem blocks the freeze. The import guard and the freeze check find a module
by its resolved path. So a tracked module replaced by a symlink to a file outside the repository is
never checked, never hashed and never recorded. It runs in every step, and the run records pass,
though the texts say files planted beside the code are caught. The three experiment modules the
steps load by path run before any check. The texts concede that much, but the answer they give, the
rerun of the reading, does not cover the planting. Five more things should be fixed before V1.
Four can lose the suite on an honest run. The commitment's and the lock's own records are first
checked after the lock is public. A step whose commit fails is stranded, and parallel steps make
that likely. Running `--battery` twice ends the suite. A one-character slip in the registering
commit ends Level 3 in this repository. The fifth is a hole: a shallow repository reads a cut
history as whole.

### Blocking

**B1. A module whose file resolves outside the repository, or that a step loads by path, runs
unchecked, and the run records still pass.** Z3 is closed for the four kinds of file it named, but
not for the mechanism.

- **Where:** `harness/freeze.py:281-283` (`Guard.problem` resolves the module's origin, and a file
  that resolves outside the repository or under the interpreter's prefixes is admitted unread), and
  `:110`, `:119-123` (`_modules` resolves the same way, so `problems` and `hashes` leave the module
  out). `harness/freeze.py:262` (the environment is everything under `sys.prefix`,
  `sys.base_prefix` and `sys.exec_prefix`) and `:229-230` (`code_problems` requires only `need`).
  `harness/level3_score.py:168-169` (`PLANTER_FILES` names 5 and `READER_FILES` 4 of the files a
  step loads, 20 in p1's planter record). `experiments/E-028-s3-plant/run.py:91-93`, `experiments/E-029-s3-read/run.py:75-82`
  and `experiments/E-010-s1test/run.py:44-46` load E-001, E-010 and E-013 with
  `spec_from_file_location`, which no finder sees. Texts: `harness/freeze.py:9-14`, `:254-258`;
  PR-008:26-34, :254-258; ladder:310-313; D-010:479-483 ("refused before any of its code runs"),
  :521-525 ("the code's checks find mistakes and files planted beside the code").
- **How checked (p1, p6):** the real command-line steps, E-028 `--seed` and E-029 `--verify`, run
  in a temporary clone registered at 23998f0. Each planted file prints PLANTED when it runs. A
  planter run record is made as E-028's steps make theirs: E-028's script runs as `__main__` with
  its prologue and guard, then its code version and `freeze.hashes` are taken and checked by
  `code_problems` with `need=PLANTER_FILES`, as `--bundle` checks them.

  | Case | Planted code ran | E-028 check | E-029 `--verify` | Planter record (`code_problems`) | `git status` |
  |---|---|---|---|---|---|
  | `haruspex/organisms.py` replaced by a symlink to its V1 source plus a line, outside the repository | yes | passes | refused, by Level 2's `git diff` only | passes; organisms.py not listed | `T` |
  | the same, `assume-unchanged` | yes | passes | passes | passes | clean |
  | `haruspex/reader.py` the same way, `assume-unchanged` | yes | passes | passes | passes | clean |
  | `harness/level3_criteria.py` the same way | yes | passes | passes | passes | `T` |
  | `harness/rescale.py` (in `PLANTER_FILES`) the same way | yes | passes | passes | refused: "does not list ... rescale.py" | `T` |
  | a symlink to an untracked file inside the repository | no | refused at import | refused at import | | `T` |
  | no symlink: `haruspex/organisms.py` edited in place, steps run by an interpreter whose `sys.prefix` is the clone's parent folder | yes | passes | passes | refused (it lists only `harness/freeze.py`) | `M` |
  | p6: E-001's, E-010's or E-013's `run.py` edited in place | yes, in each step that loads it | refused, after it ran | refused, after it ran | | `M` |
  | p8: the whole `haruspex/` folder a symlink to a changed copy outside | yes | passes | refused, by Level 2's `git diff` only | refused, by accident: `code_version` runs git where `provenance.py` resolves, so the record has no commit | `D` |

- **Why it matters:**
  - **The planter.** Nothing reruns the planting, so the planter's run records are the only
    code-level evidence of how S3 was made. The code that trains and keys the organisms
    (`haruspex/organisms.py`, `rl.py` and `behavior.py`) can be swapped by a symlink. The records
    then list the other files, all V1's, and pass at `--bundle`, `--battery` and scoring. With
    `assume-unchanged` the record's `dirty` flag is false too (p1, cases 2 and 3). An organism could
    then be trained otherwise than its kind says, while the mapping still names the kind.
  - **E-029.** The reader (`haruspex/reader.py`), Part A's prediction and truth
    (`harness/level3_predict.py`), the Part B harness and the criteria can be swapped the same way,
    and the records pass. L3.6 would catch the reading (its rerun from a fresh clone) and the scoring
    (its reimplementation), but the planting has no such backstop.
  - **Modules loaded by path.** A changed E-001, E-010 or E-013 runs before every check, so it can
    disable the checks (p6 shows it runs; the step refuses only afterwards). `harness/freeze.py:13-14`
    says these are "found through the modules that hold them", that is, after they run, and
    `:19-20` and PR-008:254-258 concede that code running before a check can defeat it, answered by
    the second checker's rerun of the reading. That answer covers E-029. It does not cover E-028,
    which loads E-001 in every planter step.
  - **The texts.** They say a step "imports nothing else from the repository that is not a Python
    source file holding its V1 content", that every file it loaded is recorded, and that the checks
    catch "changed code" and "files planted beside the code" (PR-008:254-255, D-010:523). A symlink
    at a tracked path is changed code, and it is not caught.
  - **What B1 is not.** An actor who can edit a step's own script or `harness/freeze.py` in place
    already controls that step: both run before any check (the prologue loads the freeze by path,
    `experiments/E-029-s3-read/run.py:60-64`), and PR-008:254-258 concedes that case. B1 matters
    because a symlink brings in changed code with no code of its own in the step. It is the kind of
    change the checks exist to find, and they miss it, in the one part of the protocol (the
    planting) that nothing reruns. A symlink to a whole folder, the likelier mistake, is refused,
    but only by accident (p8).
- **Fix:**
  - Find a module by where it is, not by what it resolves to. In `Guard.problem` and `_modules`,
    take `Path(origin).absolute()`. Treat any origin under the repository root as the repository's:
    refuse it if it, or any folder between it and the root, is a symlink, then compare its bytes
    with V1's.
  - Exempt only origins under the interpreter's library folders (`sysconfig.get_paths()`: stdlib,
    platstdlib, purelib, platlib). Refuse to run if the repository root lies inside any of them or
    inside `sys.prefix` or `sys.base_prefix`.
  - Load the experiments by path through one function in `harness/freeze.py` that checks the file
    (no symlink, V1's bytes) before `exec_module`. Better still, stop loading them: E-029 uses
    E-010 only for `fetch`, `fetch_pages` and `RELAYS`, and E-013 only for `reader_drift`. Both fit
    in `harness/`. E-010 itself loads E-001 by path.
  - Make `need` the whole list of repository files each step loads at V1 (20 for the planter's
    steps in p1's clean case), so that a record that leaves one out is refused.
  - Add these cases to `test_the_import_guard_refuses_planted_files_before_they_run`
    (`tests/test_e029_suite.py:457`): a symlink out of the repository, a symlink into the
    interpreter's environment, an edited by-path module, and an interpreter whose prefix contains
    the repository.
  - If the code is not changed, the texts must be: PR-008:26-34 and :254-258, ladder:310-313,
    D-010:521-525, `harness/freeze.py:9-14` and `:254-258` would have to say that symlinks and
    modules loaded by path are outside the guard, and that nothing answers them for the planting.

### Should fix before the freeze

**S1. The commitment's and the lock's records are written unchecked and first checked at
`--battery`, after the lock is public, where neither can be committed again.** Z4 is closed for the
run records, not for these two.

- **Where:** `experiments/E-028-s3-plant/run.py:290-345`. `bundle()` checks the code at the start
  (`:291`) and each run record (`:297-299`), but takes no hashes at its start, has no `unchanged`,
  and writes `planter_code` and `planter_loaded` at its end (`:340-341`) without checking them.
  `experiments/E-029-s3-read/run.py:197-222`: `lock()` does the same (`:219-220`). `verify()`
  (`:152-159`) does not check the commitment's record. `lock_checks` (`:271-285`) is first run by
  `--battery` (`:292`). `harness/freeze.py:227` checks only that the record's commit exists here,
  not that main holds it.
- **How checked (p2, case E):** a world whose commitment names a planter commit made in another
  clone, which this repository does not hold. `--verify` passes. `lock_checks` fails
  `commitment_made_at_the_frozen_code`, and `--battery` refuses: "the commitment and lock do not
  hold". This is the first step that looks.
- **Why it matters:** the bundling step computes AK-v1.2 on 40 delivered networks, about two
  CPU-hours (PR-008:272-274). A loaded file changed in that window, or a planter checkout on a
  commit that never reaches main, gives a commitment record that fails at `--battery`. By then the
  commitment is committed once, the reader has read and the lock is public: 150 to 220 CPU-hours of
  planting are lost (PR-008:268-270). A run record's commit that is in the object store but not on main passes here and fails in
  a fresh clone.
- **Fix:**
  - In `bundle()`, take `start = freeze.hashes()` after `refuse_drift()` and record
    `freeze.unchanged(start)`. Before writing `commitment.json`, check its own record with
    `code_problems`, and require every record's commit, its own and the run records', to be an
    ancestor of `origin/main`.
  - Do the same in `lock()`.
  - In `verify()`, run the commitment's items of `lock_checks`, so that the reader stops before
    reading.
  - In `code_problems`, require the commit to be an ancestor of HEAD.

**S2. A step whose commit fails leaves its output written and uncommitted, and then refuses to run
again; parallel steps make this likely.** Z4's "these commits are made by code" holds only when
the commit succeeds.

- **Where:** `experiments/E-029-s3-read/run.py:117-123` (`commit_files`: `git add` then
  `git commit --only`, with git's own identity and hooks), called after the output is written in
  `battery` (`:336-337`), `rerun` (`:187-188`), `reveal` (`:457`) and `score` (`:474-476`). The
  retry guards are `:290`, `:185`, `:445` and `:469` ("exists"). `_read` (`:166-167`) and `score`
  (`:474-475`) write the output before `freeze.unchanged`. Texts: PR-008:177-178, :186-189;
  D-010:494-500.
- **How checked:**
  - p2, case B, in a world one step before the battery, with the repository's own pre-commit
    hook installed. B1: another session's unsaved edit to `STATUS.md` holds an em dash. The hook
    refuses `--battery`'s commit (`CalledProcessError`). `battery.json` is left written and staged,
    and running `--battery` again says "battery.json exists: the battery seed is drawn once". A
    commit by hand with `--no-verify` then passes every check before the reruns. B2: `--rerun` with
    no git identity fails at its commit (exit 128), leaves its output and run record, and then says
    "this organism's rerun exists". B3: `--rerun` when a loaded file changes while it runs. It
    refuses, but the output is already written and the run record says "failed". The next run says
    "exists" again.
  - p5: in a temporary repository whose pre-commit hook takes as long as this repository's
    (`tools/check.py`, 0.74 s here), 8 steps that end together run `commit_files`' two commands, and
    7 of the 8 fail ("Unable to create '.git/index.lock': File exists"). Started 0.5 s apart, 4 of 8
    fail. Each one leaves its file written and not committed. One whose `git add` succeeded left its
    file staged, where the next plain `git commit` by any session would take it.
- **Why it matters:**
  - PR-008 runs `--score` once per organism through the pool (PR-008:187-188), and E-029's
    usage runs `--rerun` and `--score` through it (`experiments/E-029-s3-read/run.py:7`, `:9`). The
    pool runs several jobs at once, all in one clone. PR-008:174 puts the rerun in a clean clone,
    which keeps other sessions' edits out but not the steps' own contention. Steps run in the
    shared checkout meet other sessions' commits too.
  - git holds the index lock through the pre-commit hook. The hook (`tools/check.py`) checks every
    tracked file as it stands on disk, so another session's unsaved edit refuses the step's commit.
  - Each stranded step must then be committed by hand in the exact form (output and run record in
    one commit; all nine revealed files in one), which is what draft 11 set out to remove. A slip is
    permanent: one file committed alone, or a second commit.
- **Fix:**
  - Make each step resumable. When its output and run record exist and were never committed, check
    them (record completed, `code_problems` empty, output parses) and commit them instead of
    refusing.
  - Write outputs only after `freeze.unchanged`.
  - Serialize the steps' commits with a lock file under `.git/` and retry while `index.lock`
    exists.
  - Check git's identity (`git var GIT_AUTHOR_IDENT`) before the work.
  - Say in PR-008 that every orchestrator step, not only the rerun, runs in a clone of its own
    that no other session edits.

**S3. Running `--battery` in two checkouts ends Level 3 on this suite.**

- **Where:** `experiments/E-029-s3-read/run.py:290` (`freeze.ever` reads only the checkout's own
  history) and `:313-332` (`battery.json` holds `drawn_at_utc` and GitHub's record up to the draw,
  so two honest draws differ); `harness/freeze.py:84-96` (`once`: exactly one commit may add the
  file).
- **How checked (p2, case C):** `--battery` on main, and again on a branch from the lock merge
  that does not hold the first, as a second checkout would. Both pass and draw the same seed, but
  the two files differ (`drawn_at_utc` alone is enough). Once both reach main, `committed(battery.json)` is `None`,
  and `record_checks` fails `battery_committed_once` and `lock_then_battery`. After the file is
  removed, `--battery` refuses ("exists"): nothing repairs it.
- **Why it matters:** the natural way to retry a stranded `--battery` (S2) is a fresh clone.
  `battery.json`'s commit id feeds nothing (only its ancestry is checked, `:375`, `:387`), so this
  strictness protects nothing.
- **Fix:**
  - Make `battery.json` a function of public data: drop `drawn_at_utc`, and record main's updates
    only up to the one that carried the lock. The verdicts fetch the rest again anyway.
  - For `battery.json`, require one content, not one commit; keep exactly one commit for the
    commitment and the lock, whose commit ids are inputs.
  - Have `--battery` refuse unless HEAD is `origin/main`.

**S4. One wrong character in the registering commit ends Level 3 in this repository.**

- **Where:** `harness/freeze.py:56-66` (`frozen` writes the V1 line as exactly `V1 = "<hash>"`) and
  `:171-176` (every version in the history that sets V1 must be that one, and exactly one commit
  may set it). The line at V1 is `V1 = None  # set by the commit that registers PR-008, and only by
  it` (`:34`). Texts: PR-008:23-25; the docstring (`:3-5`) does not give the line's exact form.
- **How checked (p2, case D):** in a clone at 23998f0, the registering commit replaces `None` and
  keeps the comment. `freeze.problems` gives "a commit in the history sets V1 otherwise than to V1
  with V1's harness/freeze.py" and "changed since V1: harness/freeze.py". After a corrective commit
  that writes the line exactly, the first problem remains.
- **Why it matters:** the registering commit is made by hand. A substitution of `None` that keeps
  the comment is the obvious edit, and once it is pushed nothing repairs it. A corrective commit is
  a second version that sets V1. Rewriting main fails E-029's record of main, which is checked from
  main's creation. Level 3 could then never run in this repository.
- **Fix:** let `frozen` accept a trailing comment on the V1 line
  (`^V1 = "[0-9a-f]{40}"(\s+#[^\n]*)?$`, the comment kept as the registering commit has it). Or add
  a registering command outside the frozen files that writes the line exactly, sets PR-008's
  status, commits, and runs `freeze.problems` on the result before anything is pushed. Either way,
  state the line's form in `harness/freeze.py:3-5` and PR-008:23-25.

**S5. A shallow repository passes for the whole history.**

- **Where:** `harness/freeze.py:162-163` (`registration` refuses `info/grafts` only) and `:69-75`
  (`history` reads `rev-list`, which stops at a shallow boundary). E-029 reads every "committed
  once" through the same function.
- **How checked (p4):** V1 is registered by R1. A later commit X on main sets the V1 line back to
  `None`. A branch from X changes `harness/s3.py` (V1b) and registers it (R2), and main moves
  forward to R2. In the full clone, `freeze.registration(V1b)` and `freeze.problems` refuse ("2
  commits in the history set V1"). In a shallow clone whose boundary is X (no grafts file;
  `--is-shallow-repository` true), the history has 3 commits and both return nothing.
- **Why it matters:** `.git/shallow` changes what `rev-list` reads exactly as grafts do, and grafts
  are refused for that reason. In a checkout made shallow, a second registration passes, and every
  planter and E-029 step there runs V1b's changed code with every check true. Only a step in a full
  clone sees it. For the planting that may be no step before `--battery`, and then S1's loss
  follows.
- **Fix:** refuse when `git rev-parse --is-shallow-repository` says true, beside the grafts check.

### Minor

- **m1. `public_checks` counts a hole after the battery's prefix as a contradiction, and nothing
  makes a contradiction final.** In p2 case G, GitHub's list, missing one update after the battery's prefix but
  ending at origin, gives `current` all true and `agrees` failing `now_main_record_unbroken`.
  `--verdicts` says "Level 3 is not claimed on this suite (PR-008)". Run again once the list is
  whole, it passes. `experiments/E-029-s3-read/run.py:427` puts
  `main_record_unbroken` over the whole current list among the "agrees" checks, although a list
  missing a recent update is a view not yet current (Z5's own distinction). `--verdicts` writes
  nothing when it refuses and can be run again (`:490-498`), while PR-008:171-172 says a difference
  fails Level 3. Fix: make the continuity of updates after the recorded prefix a "current" check.
  Write `verdicts.json`, with its failures, on every run and commit it.
- **m2. The relays' answers are compared as whole JSON objects.** `experiments/E-029-s3-read/run.py:323-324`
  and `:424-425`. (GitHub's entries are cut to six named fields first, `:235`.) Both relays serve
  identical objects today (p3: seven info fields, four beacon fields). But a field a relay adds
  after the battery becomes a "contradiction", and a relay that is retired makes every later
  `--verdicts` say "try again" forever. Fix: compare named fields (info: `hash`, `genesis_time`,
  `period`, `public_key`; beacon: `round`, `randomness`, `signature`), and say in PR-008 what
  happens if a relay is gone.
- **m3. A stale bundle folder is not ignored and not flagged.** `experiments/E-028-s3-plant/run.py:309`
  makes `blind/s3/.bundle-*`. `except BaseException` (`:321-323`) does not run on SIGKILL or
  SIGTERM, which the pool and the kernel's memory cap send. In p2 case F, a folder like that holding
  one `weights.pt` is untracked and not ignored. `git add blind/s3`, the way the suite test commits
  the bundle (`tests/test_e029_suite.py:178`), would add it, and `--verify` passes. The reader's rerun makes the
  leak harmless to the readings, but it would publish a second rescaling of some networks. Fix: make
  the temporary folder under `blind/s3/secret/` (ignored, same filesystem). Have `verify` refuse any
  file under `blind/s3/` that is neither `commitment.json` nor listed.
- **m4. The steps commit under git's configured identity.** `experiments/E-029-s3-read/run.py:120`.
  The project's instructions require the owner identity set on each commit, because the site's
  deploy checks the commit author (`CLAUDE.md:58-60`). In this checkout the configured name is not
  that identity. `GIT_AUTHOR_*` and `GIT_COMMITTER_*` in the environment do it. Say so in E-029's
  docstring and PR-008.
- **m5. A guard refusal during an attempt counts as a failed attempt.** `experiments/E-028-s3-plant/run.py:201-209`
  (`except Exception`) catches the guard's `ImportError`. `freeze.GUARD.refused` is read only by
  `problems` at a step's start (`harness/freeze.py:215`). No honest run imports a new repository
  module after its start (every repository import inside a function names a module already loaded),
  so this is a channel for planted files only. Fix: check `GUARD.refused` in `unchanged`.
- **m6. A sparse checkout cannot make the steps' commits.** `git add` refuses paths outside the
  sparse patterns: p2's first run stopped there (its `git add blind/s3`). Say that the steps need a
  full checkout.
- **m7. The suite seed is the planter's own randomness, and it can be drawn again before
  training.** `experiments/E-028-s3-plant/run.py:126-134`. PR-008:229-230 says S3 is "drawn by a
  seed nobody chose", and PR-008:259-262 lists the ids, the audit order and the factors but not the
  seed. The planter could redraw until the mixture's variants suit it. List it, or derive the seed
  from the planter's secret and a drand round after the secret's hash is committed.
- **m8. The commitment and the lock are still committed by hand** (PR-008:128-132, :147-148), the
  two commits whose ids enter the record. A slip in either is as permanent as S3's.
- **m9. Long planter runs in a shared checkout.** `run_one` (`experiments/E-028-s3-plant/run.py:230`,
  `:244`) refuses at its end if a loaded file changed on disk while it ran. A branch switch by
  another session in the same checkout loses every run in flight (3 to 4 CPU-hours each). This
  fails safe; say in PR-008 that the planter works in a clone of its own.
- **m10. Texts.** PR-008:118-119 is indented two spaces where its list item has three.

### The eighth review's items

| Item | Status | Evidence |
|---|---|---|
| Z1 | **Closed.** A second lock, a hidden battery, a second reveal and a second registration through a merge are each refused; an honest merge of the lock's branch passes. A shallow repository reads a cut history (S5). | `tests/test_harness_freeze.py:179-229`, `tests/test_e029_suite.py:324-358`, test run below; p2 A; p4 |
| Z2 | **Closed.** `REPOSITORY` holds GitHub's id (`harness/level3_score.py:167`), which matches the repository today (p3). `--battery` refuses another and records it (`experiments/E-029-s3-read/run.py:297-299`, `:314`), and `check_battery`, `record_checks` and `public_checks` require it. The list is fetched by name, the id checked beside it. | p3, reading |
| Z3 | **Closed for its cases, not for the mechanism (B1).** Bytecode, extension modules, shadowing packages, changed sources and `json.pyc` beside a script are refused before they run. Symlinks, an interpreter whose prefix holds the repository, and modules loaded by path are not. | tests; p1; p6 |
| Z4 | **Partly closed.** Run records are judged on what their step loaded; `--bundle` checks the planter's run records and `--battery` the commitment's and lock's. The commitment's and lock's own records are checked only after the lock (S1). The steps' commits strand on failure (S2, S3). | p2 B, C, E; p5 |
| Z5 | **Closed, with one misplaced check (m1).** Staleness and network errors say "try again". A hole in the list after the battery's prefix still reads as a contradiction. | p2 G; tests |
| m1 | **Closed.** The bundle is written to a temporary folder and moved into place. A folder left by a killed step is not ignored (m3). | `tests/test_e028_planter.py:255-268`; p2 F |
| m2 | **Closed as asked.** `need` is a lower bound of 5 and 4 files, which B1 shows is not enough. | p1 |
| m3 | **Closed.** E-029's git calls go through `freeze.git` (`experiments/E-029-s3-read/run.py:105-110`). Grafts are refused in every step by `registration`; shallow repositories are not (S5). | reading, p4 |
| m4 | **Closed in the texts** (ladder:399-401, PR-008:57-59). | reading |
| m5 | **Closed in the text** (PR-008:249-253). p7 bears on the open question: for two long-lived repositories, the list's oldest entry is from 2023-03-07, so it keeps updates for years, not weeks. | p7 |
| m6 | **Closed in the text** (PR-008:259-262), except the suite seed (m7). | reading |
| m7 | **Closed in the text** (PR-008:189-190, :263-264). | reading |
| m8 | **Closed.** PR-008:6 and ladder:157 name draft 11; D-010:445 reads "The end-to-end test". | reading |

### What was checked and found sound

- **The whole-history rules meet ordinary work (p2, case A).** In a clone holding this repository's
  real history, the lock was committed on a branch and merged into main with `--no-ff` beside an
  unrelated change. A branch forked before V1, at 99f3bff, was merged in after the battery. The
  repository's own pre-commit hook was installed. With all that, `registration` is clean before and
  after the merge, and `committed(lock.json)` finds the lock. `--battery`, 40 `--rerun`, `--reveal`,
  40 `--score` and `--verdicts` all pass, and the steps made 82 commits of their own. No record check
  and no verdict check fails. Their author came from `GIT_AUTHOR_*` in the environment (m4).
- **`commit_files` keeps other sessions' staged changes out (p5).** With another change staged,
  the step's commit holds its own file alone, and the other change stays staged.
- **A library's lazy import does not meet the guard here.** The repository root, first on the path,
  holds no top-level `.py` file and no package with an `__init__.py`. Every repository import made
  inside a function (`haruspex/level0.py:55`, `haruspex/behavior.py:38`, `:43`, `:479-480`,
  `haruspex/goals.py:128`) names a module the steps have already loaded.
- **The tests.** All 76 tests in the four Level 3 files pass at 23998f0.
- **The import guard.** It admits V1's source and refuses everything the tests plant (the test run
  below). A symlink to an untracked file inside the repository is refused at import (p1).
- **`registration`.** It refuses a second registration and a corrective commit (p2 D, p4's full
  clone). It accepts this repository's real history with a branch forked before V1 merged in
  after the battery (p2 A).
- **The bundle cannot run code in a reading process.** `haruspex/model.py:77` loads with
  `weights_only=True`.
- **The public sources (p3).** GitHub's id for the repository is the one frozen in the code.
  GitHub's list for main has 111 updates, a creation and then pushes only, unbroken, ids in time
  order, timestamps in the format E-029 parses. Both drand relays serve equal chain information and
  beacons.
- **No file the protocol commits once was ever committed in any branch of this repository.**
  `git log --all` finds no commit touching `blind/s3/`, `experiments/E-029-s3-read/lock.json` or
  `battery.json`, and none setting V1 in `harness/freeze.py` (`-G '^V1 = "'`). So `ever` and
  `registration` start clean.

### Probes

Each is a script with its JSON output and a `.time` file (`/usr/bin/time -v`). CPU time is user
plus system, including waited-for children.

- `p1_symlink_guard.py`: B1, the real command-line steps in a temporary clone. 114 CPU-seconds,
  through the pool.
- `p2_steps_commit.py`: Z1, S1 to S4, m1 and m3: the real E-029 functions in a temporary clone
  holding this repository's history, with its own pre-commit hook. 643 CPU-seconds, through the
  pool.
- `p3_public.py`: the public record and both relays, read-only (about eight requests). Under 1
  CPU-second.
- `p4_shallow.py`: S5. Under 1 CPU-second.
- `p5_parallel_commits.py`: S2, parallel commits in a temporary repository. Under 1 CPU-second.
- `p6_by_path.py`: B1, the modules loaded by path, with p1's helpers. 44 CPU-seconds, through the
  pool.
- `p7_activity_retention.py`: the age of GitHub's activity lists, read-only (four requests). Under 1
  CPU-second.
- `p8_folder_symlink.py`: B1, a package folder replaced by a symlink, with p1's helpers. 15
  CPU-seconds, through the pool.
- The four Level 3 test files at 23998f0 (`tests.txt`, `tests.time`): 76 passed in 16.6 minutes,
  through the pool, with bytecode writing and pytest's cache off. 1,331 CPU-seconds.

Total CPU, probes and test run: 2,148 CPU-seconds, about 36 CPU-minutes, plus a few seconds of
first attempts that stopped early (p2's first run met m6; p4's first used a fetch that the shared
clone refused).
