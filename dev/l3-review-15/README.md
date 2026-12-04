# Fifteenth review of Level 3: draft 17 (2026-12-02)

A fresh session checked whether draft 17 (commit 4fd02b3 on branch `l3-draft17`, merged into main
at b193fc7) can be frozen as V1 and registered as PR-008. It checked whether draft 17 closes the
fourteenth review's items (`dev/l3-review-14/`: S-1, S-2, m-1 to m-3) and looked hardest at what
draft 17 adds:

- the executable check in `freeze.hooks_problems` (frozen code) and in `tools/register.py`;
- the hook check in `tools/check.py`'s `frozen_problems`, the commit and merge-commit hook on main;
- `tools/install-hooks.sh` installing only V1's hooks once registered;
- `freeze.recorded` reading the run record, which E-029's `made` and the push check both use;
- the new texts in PR-008, D-010's Draft 17 section, the ladder note and the docstrings of
  `tools/pre-push`, `tools/install-hooks.sh` and `tools/check.py`.

This session opened nothing under `blind/`, touched no other worktree, changed no tracked file, no
git configuration of this repository and no installed hook (it only read the shared hooks folder:
it holds b193fc7's `tools/pre-commit` and `tools/pre-push`, byte for byte). The probes work in
temporary clones of b193fc7 (`git clone --shared`, objects borrowed), each given an empty V1 commit
under a test identity, the real hooks from `tools/install-hooks.sh`, a local bare origin and the
real `tools/register.py`, with git's global and system configuration replaced by an empty file
(`common.py`, adapted from the fourteenth review's). Each probe deletes what it made. Local paths in
the outputs are written as `<tmp>`, `<repo>`, `<venv>` or `<home>`. Nothing was pushed to GitHub.

## Verdict

**Ready to freeze. Nothing is blocking and nothing must change in the code before the freeze.**
Five findings are minor; m-1 to m-3 are best handled at the registration, which needs no new
draft: PR-008's text can be edited in the registering commit (`tools/register.py:8-10`), and m-2's
fix is deleting old branches.

- No finding is a way to choose a result after seeing something. Draft 17 adds refusals only.
- No honest step sequence the probes built is refused, and nothing draft 17 adds can refuse a step
  for good: a step whose commit a hook check refuses leaves its files written and commits them when
  run again (p4), and every honest commit, merge and install tried passes (p1, p2, p3). The six
  Level 3 test files pass (TESTS).
- What draft 17 adds does what its tests say, and each of its tests fails when its fix is undone
  (p5). The executable check agrees with git on all ten hook layouts tried (p3). Every record a step
  writes satisfies the stricter `recorded`, including a step made again after its commit was refused
  and two clones merged keeping either side's record (p4, and the E-029 suite in the tests).
- Again the newest mechanism reaches a little less than its texts say, but this time only in the
  hooks layer around the floor, not in the floor itself (V1's pre-push, unchanged):
  - m-1: the commit-hook check cannot see the commit hooks themselves: a pre-commit that git skips
    refuses nothing, and a revert or cherry-pick on main runs no commit hook. The texts say a step
    "and any commit on main" refuse in a clone whose installed hooks git would not run (PR-008:90-91).
  - m-2: the install script's refusal is in draft 17's copy only. Two branches on GitHub
    (`l3-draft13`, `l3-draft14`) carry an older script that installs, from a worktree, a pre-push
    that never runs V1's check into the hooks folder every worktree shares. With an ordinary commit
    that weakens main's unheld check and a revert of the lock, that ended Level 3 in p1. Deleting
    the old draft branches before the registration removes it.

## Blocking

None.

## Should fix before the freeze

None.

## Minor

**m-1. The commit-hook check cannot see the commit hooks, and the texts say it reaches every commit
on main.**

- **Where:** `frozen_problems` (`tools/check.py:205-228`) adds V1's `hooks_problems` at `:223`. It
  runs only when git runs the pre-commit or pre-merge-commit hook, which is the working tree's
  `tools/check.py`. The claims: PR-008:90-91 "a step, and any commit on main, refuses in a clone
  whose installed hooks are not V1's or that git would not run"; PR-008:115-117 "a push from a
  clone whose installed hooks are not V1's that makes no commit on main there (a step or a commit on
  main refuses in such a clone)"; D-010:808-810; the ladder at 211-212; `tools/pre-push:10-11`;
  `tools/check.py:206-210` ("every clone that commits on main ... then finds a hook git would not
  run").
- **How checked (p1):**
  - `pre_commit_not_executable`: pre-commit at mode 644, the rest V1's. `hooks_problems` lists
    pre-commit, and a commit on main goes through with only git's hint. Harmless here, since the
    pre-push is V1's and judges the push.
  - `every_hook_not_executable_then_a_slip_on_main`: all three hooks at mode 644 (as a copy that
    drops modes leaves them). A slip in `harness/freeze.py` is committed on main and pushed with
    only git's hints; origin's main then fails the registration for good. This is the fourteenth
    review's S-1 for the whole folder; the step check refuses such a clone, but a commit on main
    there does not.
  - `hooks_run_by_revert_cherry_pick_commit`: a revert and a cherry-pick run no commit hook (a
    marker hook), as PR-008:112-113 says.
- **Why it matters:** a hook that does not run cannot report that hooks do not run. A clone whose
  commit hooks git skips is, for the guard, a clone without hooks, which PR-008:113-114 already
  leaves out; but the sentences above tell the operator such a clone is caught at its next commit
  on main, which it is not.
- **Fix (text):** "a step refuses in a clone whose installed hooks are not V1's or that git would
  not run, and a commit or merge on main made through V1's commit hooks refuses where the pre-push
  is not V1's or not executable; a clone whose commit hooks git skips is a clone without hooks, and
  a revert, a cherry-pick, a rebase or a fast-forward runs no commit hook". PR-008 in the
  registering commit; the docstrings and the ladder note at the next draft, if there is one.

**m-2. Older branches carry an install script without the refusal, and a pre-push without the
floor.**

- **Where:** the refusal is `tools/install-hooks.sh:15-27`, in draft 17's copy. A worktree runs its
  own branch's copy. On GitHub, `l3-draft13` and `l3-draft14` hold a script that installs into the
  shared hooks folder (`git rev-parse --git-path hooks`) and a pre-push that never runs V1's check
  (draft 13's runs the working tree's `tools/check.py --push`, draft 14's the remote's main's and the
  pushed tip's). `l3-draft15` and `l3-draft16` install a pre-push that does run V1's check, so the
  floor holds there. `l3-draft5`, `l3-draft12` and `rl-replication` install only a pre-commit, into
  `$root/.git/hooks`, which fails in a linked worktree. PR-008:93 says hooks are installed from main
  only, never from a branch, and PR-008:91-92 that the script installs only V1's.
- **How checked:**
  - p2 `worktree_on_draft16_branch`, `worktree_on_draft14_branch`: each old script exits 0 and
    replaces the hooks the main worktree uses; `hooks_problems` there then lists pre-push.
  - p1 `old_branch_hooks_cleanup_by_revert`, in a registered clone with V1's hooks:
    1. A commit to `tools/check.py` on main that drops the call to `output_problems` ("a
       refactoring"): its commit and its push pass, since nothing holds that file.
    2. A lock committed on main and pushed (passes).
    3. `sh tools/install-hooks.sh` in a worktree on draft 14's commit: exit 0, the shared hooks are
       draft 14's.
    4. `git revert` of the lock commit on main, then a push: the revert runs no commit hook and the
       push goes through ("check --push: 0 problem(s)", from draft 14's pre-push running main's
       weakened check). Origin's main: `lock.json` ever held, `once` None, so every later step
       fails `lock_committed_once`, for good.
  - The same with V1's hooks (p1 `control_v1_hooks_revert_of_the_lock`): the revert is refused at
    the push by V1's floor. The same with the cleanup made as a commit on main (p1
    `old_branch_hooks_cleanup_committed_on_main`): draft 17's commit-hook check refuses it, naming
    pre-push, as it should.
- **Why it matters:** each slip is ordinary (an unheld file refactored, an old branch checked out in
  a worktree and its hooks installed with the repository's own command, a revert) and together they
  end Level 3 with no refusal before the push. It needs three slips, one of them against PR-008:93's
  rule, so it is minor; but its fix costs nothing.
- **Fix (operational, no new draft):** before the registration, delete the old draft branches (at
  least `l3-draft13` and `l3-draft14`; every branch on GitHub today, `l3-draft5` to `l3-draft17` and
  `rl-replication`, is merged into main at b193fc7, so nothing is lost) locally and on GitHub, and
  keep no branch begun before draft 17 that someone might check out in a worktree. Optionally one sentence in PR-008 (registering commit): "branches begun before V1 are
  deleted at the registration; a worktree on one would run its own, older install script".

**m-3. "Main's check may grow stricter but never judges in V1's place" is true of the push only.**

- **Where:** PR-008:95-98; `tools/check.py` is not held (`tools/check.py:68`, PR-008:95). The commit
  hooks run main's own `tools/check.py` (`tools/pre-commit:3`), so at a commit or merge on main,
  including the new hook check (`tools/check.py:223`), main's check judges alone, and nothing makes
  it only "grow stricter".
- **How checked:** p1 `old_branch_hooks_*` step 1: a commit that removes the output check from
  main's `tools/check.py` passes its commit hook and its push through V1's check.
- **Why it matters:** the decision not to hold the file is stated and reasoned; the sentence should
  not read as a rule that something enforces. The new hook check is an early warning by the same
  logic as the rest of the commit hook (PR-008:111-112), not part of the floor.
- **Fix (text, registering commit):** "main's check may change, since nothing holds it: at the push
  it never judges in V1's place; at a commit it is only an early warning, the hook check among it".

**m-4. The install script refuses for good after the conclusion, and its message misleads in two
honest cases.**

- **Where:** `tools/install-hooks.sh:15-27` finds V1 in HEAD, main or origin's main and then always
  compares; every commit after the registration sets V1, so this holds after L3.6 too.
- **How checked (p2):**
  - `after_the_conclusion`: the conclusion, then a change to `tools/pre-push` on main (allowed
    then) and a push: a fresh clone's install is refused, "PR-008 is registered: tools/pre-push here
    is not V1's", and will be in every clone until the script changes.
  - `shallow_clone`: V1's objects are missing, so the script reports that `tools/pre-commit` "here
    is not V1's" (git's own line just before it says the path is not in V1).
  - `local_main_behind_origin_registered`: a clone on main, not yet pulled, whose hooks differ from
    V1's, is told to "Install the hooks from main", while it is on main.
- **Why it matters:** none for Level 3 (the script is held until L3.6, steps refuse shallow clones,
  and pulling clears the second case); the first is a trap for whoever changes a hook after L3.6.
- **Fix:** after L3.6, when the script may change: stop refusing once PR-008 at HEAD or main is
  concluded. Optionally, at the next draft: say "V1 is not in this clone (shallow?)" when
  `git cat-file -e "$v1"` fails, and "pull main" when HEAD is main but behind origin's.

**m-5. The registering tool's executable check has no test.**

- **Where:** `tools/register.py:69`.
- **How checked (p5):** with ` or not os.access(hooks / hook, os.X_OK)` removed, the registering
  tool's tests still pass. Every other draft 17 fix fails at least one test when undone.
- **Fix:** in `test_the_registering_commit_is_made_and_checked_by_the_tool`, a hook at mode 644
  refused before the commit. Cheap, but not needed for the freeze: p3 shows the check works.

## The fourteenth review's items

| Item | Status | Evidence |
|---|---|---|
| S-1 | **Closed.** `hooks_problems` (`harness/freeze.py:479-492`) and `tools/register.py:69` require each hook to be executable. `os.access(X_OK)` agrees with git on whether a hook runs in all ten layouts tried (modes 755, 700, 744, 711, 750, 644, 600; a link to an executable file, to one that is not, a dangling link). The registering tool accepts hooks linked to the working tree's files and refuses a pre-merge-commit at mode 644. Residual: the registering tool's check is untested (m-5). | p3; p5 |
| S-2 | **Closed as proposed** (fixes 1 to 3 made, fix 4 declined with the reason stated at PR-008:95-98). The fourteenth review's scenario now fails twice: the branch's install is refused with the shared hooks unchanged, and a commit or merge on main with a branch's pre-push is refused. A clone whose hooks predate V1 is told to install at main, and then commits. Residuals: the commit-hook check does not see the commit hooks themselves (m-1); older branches' install scripts (m-2); main's check judges commits alone (m-3). | p1; p2; p5; tests |
| m-1 | **Closed.** `recorded` (`harness/freeze.py:186-203`) reads the record: a record that says failed, committed by hand, is refused at the push, and records made by the steps pass (p4). The optional part (V1's `code_problems` on the record) was not taken; only a record written by hand can fail it, since `written` and the steps check it before committing. | p4; p5; tests |
| m-2 | **Closed.** PR-008:107-110. | reading |
| m-3 | **Closed.** PR-008:13-19 names drafts 15 to 17 and the twelfth to fourteenth reviews. | reading |

## Each actor, and what they could choose after seeing

- **The planter:** unchanged. A hook refusal at the bundle's commit leaves the bundle written, and
  running the step again commits the same files (`experiments/E-028-s3-plant/run.py:341-347`); no
  new point lets it plant again.
- **The reader:** unchanged; locks once.
- **The orchestrator:** unchanged. It sees the reruns before the reveal and can stop the suite,
  which counts as not met. The stricter `recorded` gives it no choice: a step's record either is
  the one the step wrote or is refused at the push.
- **Anyone who can push to main:** from a clone whose V1 pre-push is installed and executable,
  every slip tried is refused. From a clone whose commit hooks git skips (m-1), or whose hooks an old
  branch's script installed (m-2), nothing judges a push that makes no commit through V1's commit
  hooks. `--no-verify` remains, as PR-008 states.
- **Anyone who can write files in a clone:** as before (hooks and the interpreter's start-up run
  code). Nothing draft 17 adds reads a value a writer could set to pass a check it should fail.

## What was checked and found sound

- The six Level 3 test files pass at b193fc7 (TESTS).
- **The commit-hook check refuses no honest commit (p1).** It passes the first commit on main after
  the registration, a merge commit on main (pre-merge-commit), a commit in a linked worktree that
  has main checked out (its `--git-path hooks` is the shared folder), a commit made from a
  subdirectory, a commit in a clone made with `--no-checkout --shared` and then checked out, the
  conclusion, and commits after the conclusion with hooks from before V1. The registering commit
  is not judged by it (HEAD does not set V1 yet), and the registering push passed. It refuses a
  commit and a merge on main in a clone whose pre-push predates V1, with a message that names the
  hook and the fix; after `sh tools/install-hooks.sh` at main the same commit passes.
- **The install script refuses no honest install (p2).** A fresh clone at a path with spaces, under
  `sh` (dash), dash, `bash --posix` and `busybox sh`; a worktree on a branch after V1 that leaves
  the hooks alone; a detached HEAD at V1 (whose V1 line is None: V1 is found from main); a clone
  without an origin; a run from a subdirectory; `core.hooksPath` relative (with a space) and
  absolute. In each, `hooks_problems` is then empty. A changed pre-commit or pre-push is refused
  under every shell, before anything is written: the shared hooks are byte for byte as before. Under
  `set -e`, a pipeline's status is its last command's (`head`, `cmp`), so a missing ref or file
  falls through to the next candidate or to the refusal, never to a silent exit.
- **The executable check matches git (p3)**, as in S-1's row above.
- **`recorded` accepts every record the steps write (p4).** Outputs and records made with the
  clone's own `Run` and `dump`, committed by the clone's `freeze.commit` and pushed through the real
  hooks: a rerun; a rerun whose commit was refused by a hook check and made again (its record read
  as E-029's `written` reads it); the same rerun made in two clones with different records and
  merged, keeping either side's record (both commits recorded); a score whose record holds NaN and
  the verdicts; a clone with `core.autocrlf=true`. A record that says failed, committed by hand, is
  refused at the push and `made` would refuse it too. The E-029 suite in the tests runs every step
  through `made` and `record_checks("final")`.
- **Draft 17's tests bite (p5):** with each fix undone in a scratch clone (the executable check,
  the commit hook's hook check, the install script's refusal, the record's content), the tests that
  name it fail; with nothing undone, all six pass.
- The history-wide read refuses nothing at the registration: no commit in any ref of this
  repository (190 commits) holds a path under `ONCE` or `MADE`, or under `blind/s3`.
- The pool runs a step in a `systemd-run --user --scope` of its own, with the same environment and
  no mount namespace, so a hook's mode reads the same inside a step as outside it (reading the
  pool's script).
- The texts: PR-008:13-19 (status), 107-110 (the recurring refusal), D-010's Draft 17 section and the
  log entry say what draft 17 did; apart from m-1 and m-3 they agree with the code.

## Probes

Each probe's script, output and `/usr/bin/time -v` file are in this folder (`common.py` holds what
they share). The pool ran everything.

- The first run of the tests was broken by this session, not by the code: while it ran, this
  session deleted a scratch folder that the run was using as its temporary directory (pytest's
  `pytest-of-*` under the scratch area), and every test that made a temporary folder after that
  failed or erred (`tests.first.txt`, "17 failed, 93 passed, 29 errors", every error a missing
  folder under the deleted one). The second run (`tests.txt`) used a folder of its own.
- p2 ran twice: the first run's check of whether HEAD sets V1 matched a comment, so it said true
  wrongly; the verdicts were the same. p5 ran twice: the first run left git's test identity in the
  tests' environment, which overrides the identities the tests set, so one unchanged test failed.
- About 10 CPU-seconds of untimed reads (git greps of branches and history, the shared hooks folder,
  mount options) are counted as an estimate.

| Probe | What it does | CPU, user + system (s) |
|---|---|---|
| tests | the six Level 3 test files (`tests.txt`) | 949.0 |
| tests, first run | broken by this session's cleanup (`tests.first.txt`) | 861.6 |
| p1_commit_hook | the commit-hook check on honest commits and where the texts say it reaches; the old-branch chain | 60.2 |
| p2_install | the install script in 13 setups and four shells; old branches' scripts; after the conclusion | 39.8 |
| p2_install, first run | the same, with a wrong HEAD check | 41.5 |
| p3_exec | the executable check against git in ten layouts; the registering tool | 29.4 |
| p4_records | records made by `Run`, committed by `freeze.commit`, pushed through the hooks | 60.3 |
| p5_mutations | each draft 17 fix undone, its tests run | 23.5 |
| p5_mutations, first run | the same, with the test identity left in | 25.9 |
| untimed reads | estimate | 10 |
| **Total** | | **2101.2 (0.58 CPU-hours)** |
