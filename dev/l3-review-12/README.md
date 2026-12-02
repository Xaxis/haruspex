# Twelfth review of Level 3: draft 14 (2026-12-02)

A fresh session checked, at 62d6322 on branch `l3-draft14` (draft 14), whether draft 14 can be
frozen as V1 and registered as PR-008. It checked whether draft 14 closes the eleventh review's
items (`dev/l3-review-11/`: B-1, B-2, S-1 to S-4, m-1 to m-9) and looked hardest at what draft 14
adds:

- the guard around main: `tools/check.py` (`push_problems`, `registered_problems`,
  `record_problems`, `frozen_problems`, `freeze_at`, `ends`) and `tools/pre-push`, which now run V1's
  own `harness/freeze.py` and the pushed tip's and the remote main's `tools/check.py`, all read
  from git;
- main only moving forward, from now on;
- `provenance.pin_threads` in every `Run` and in `--bundle`;
- `freeze.fetch` and `steps_lock`, the refusals' push-or-pull wording, and `tools/register.py`'s
  author and hooks requirements and its restore order;
- the new texts: PR-008's guard and steps paragraphs, the 30-day rule, the conclusion with
  `outcome = "not met"`, and the known weaknesses.

This session opened nothing under `blind/`, touched no other worktree, changed no tracked file, no
git configuration of this repository and no installed hook. Its probes are the scripts and outputs
in this folder. The guard probes work in temporary clones of this branch (`git clone --shared`, or
copied for a clone that must not see new objects), each given an empty V1 commit under a test
identity (the registering tool now registers only as V1's author), the real hooks from
`tools/install-hooks.sh`, a local bare repository as origin, and the real `tools/register.py`, with
git's global and system configuration replaced by an empty file. They delete what they made. Local
paths in the outputs are written as `<tmp>`, `<repo>`, `<venv>` or `<home>`. Nothing was pushed to
GitHub; GitHub's public API was only read.

## Verdict

**Ready to freeze once three should-fix items are made. Nothing is blocking.** Three findings
should be fixed before the freeze and eight are minor.

- No finding is a way through a check of the record, and no finding is an honest failure in frozen
  code that the procedure cannot avoid. Every eleventh-review item is closed (one minor residual).
- B-2 is closed for thread counts: under ten thread environments, a sitecustomize that limits every
  BLAS to one thread among them, the rerun is one file (p2).
- What remains is in the guard and the texts. The guard can be disabled by an ordinary commit that
  it passes, fails open on a force push from a clone that has not fetched, and runs the pushed
  commit's code in its own process (S-1). It keeps no second commit of an output off main, which
  ends Level 3 for good (S-2). Two variables that choose numerical kernels still make a rerun
  another file, and the texts, one of them a frozen docstring, say the outputs are the same whatever
  the environment sets (S-3).
- S-1 and S-2 are in `tools/check.py` and `tools/pre-push`, which the freeze does not cover. They
  must be in place before the registering push, since that is the first push the guard judges as
  registered. S-3's text fix touches `experiments/E-029-s3-read/run.py`'s docstring, so it must land
  before V1.

This is the third review in a row that found no way through a check on the record. The two before
it each found that the draft's own additions failed. This one finds draft 14's additions sound in
what they claim (the guard now agrees with the freeze on the registration and the frozen files in
every case p1 and the tests build), and short of what the texts claim for them in the cases below.

## Should fix before the freeze

**S-1. The guard can be disabled by a commit it passes, fails open on a force push from a clone
that has not fetched, and runs the pushed commit's code in its own process.**

- **Where:**
  - `registered_problems` (`tools/check.py:123-137`) checks the registration and the frozen files,
    never the guard's own files, and `tools/check.py` is not frozen. The hook runs the check "as the
    pushed tip and the remote's main hold it" (`tools/pre-push:29-36`). So once one push brings a
    changed `tools/check.py` to main, every later push is judged by it, on both sides.
  - The hook keeps a revision only if it is a commit here (`tools/pre-push:25-27`), and skips one
    whose `tools/check.py` has no `push_problems` (`:31-32`). When the remote's main is unknown here
    and the pushed commit is from before draft 13, no check runs and the hook exits 0 (`:41`).
    `push_problems`' own refusal of an unknown remote tip (`tools/check.py:197-199`) never runs.
  - Each check is `exec`'d in the hook's own process, the pushed tip's first (`tools/pre-push:25`,
    `:33-35`). The pre-commit and pre-merge-commit hooks run the working tree's `tools/check.py`
    (`tools/pre-commit:3`).
- **How checked (p1):**
  - *guard_weakened_then_slip.* One line of `push_problems` changed (its loop over the updates made
    empty), as a refactoring slip could: the commit hook passed ("0 problems") and so did the push.
    Then a slip in `harness/freeze.py` that keeps the V1 line, pushed: "0 problems". The freeze then
    refuses every step for good: "a commit in the history sets V1 otherwise than to V1 with V1's
    harness/freeze.py".
  - *force_push_from_a_stale_clone.* A clone with its own objects, made at the registration, its
    main reset to a commit of 2026-11-30 whose check has no `push_problems`; origin's main moved on.
    `git push` was refused by git ("fetch first"). `git push -f` went through, the hook printing
    "check --push: 0 problem(s)". origin's main no longer descends from the registration. On GitHub
    that update is a `force_push`, and `main_only_moved_forward`
    (`experiments/E-029-s3-read/run.py:386`) then fails for good.
  - *code_from_a_merged_branch_runs_in_the_hook.* A branch whose `tools/check.py` writes a file and
    calls `os._exit(0)` when loaded was merged into main (the pre-merge-commit hook loaded it and
    passed), then a slip in `harness/level3_score.py` was committed past the commit hook. The push
    went through with no output, and the file was written by the pre-push hook.
- **Why it matters:**
  - PR-008:69 and D-010:654 say main "is never deleted and only moves forward, before the
    registration and after it"; `tools/pre-push:5` says "Either refusing refuses the push". The
    guard is the only thing between a slip and main (the eleventh review's B-1).
  - The first case needs only an ordinary edit of a file nobody treats as frozen, during the weeks
    Level 3 runs, in the file whose public-record rules are edited from time to time.
  - The second is what a session does in a stale clone when a push is refused. Before the
    registration too, it ends Level 3 in this repository: GitHub's record must show main only moving
    forward from its creation (PR-008:235-238). Today it does: creation, then 114 pushes, unbroken
    (p5 b).
  - The third: on every push to main the hook executes whatever `tools/check.py` the pushed commit
    holds, including a branch merged from elsewhere that nobody ran. In a public repository that is
    code from git running on `git push`, and the guard's result depends on it.
- **Fix:**
  1. The hook fails closed: it refuses when the remote's main is not a commit here ("fetch, merge,
     push again"), and when no check could be loaded although the remote's main is known.
  2. A floor no later commit can lower: once the remote's main is registered, also run V1's
     `tools/check.py`, read from git at V1. Or have `registered_problems` hold `tools/check.py` and
     `tools/pre-push` as V1 does until L3.6, as it holds the frozen files (then a guard fix needs a
     branch until L3.6).
  3. Run each check in a child process (`python3 -I` on the source read from git), V1's and the
     remote main's first, and count a non-zero exit or a missing summary line as a refusal, so one
     check's code cannot end or patch another's. The same for `tools/pre-commit`, which could run
     HEAD's or V1's check rather than the working tree's.
  4. Turn on GitHub's ruleset for main that blocks force pushes and deletions. It holds for every
     clone, stale hooks and `--no-verify` included, and the forward-only rule rests on GitHub's
     record anyway. Today main is not protected and has no ruleset (p5 b). This is the owner's
     setting to make.
  5. PR-008:76-80, where the guard does not reach: add a change to the guard itself (until fix 2),
     a force push from a clone that has not fetched (until fix 1), and that the hook runs code from
     the pushed commit (until fix 3).
  - None of this is frozen code. Items 1 to 3 and 5 must be in place, and installed, before the
    registering push.

**S-2. The guard keeps no second commit of the commitment or the lock, and no second content of a
step's output, off main, and either ends Level 3 for good.**

- **Where:**
  - "Committed once" (the commitment and the lock; `committed`,
    `experiments/E-029-s3-read/run.py:200-204`) and "made once" (the battery, reruns, reveal, scores
    and verdicts; `additions` and `made`, `:193-226`) read the whole history, so a second commit of
    the lock, or a second content of an output, can never be removed.
  - PR-008:101-104: "A step's commit is pushed before the step is run again anywhere. A clone whose
    step output main already holds from another commit is merged only if the two are one file;
    otherwise its commit is discarded unpushed." Each step refuses what its own checkout or main
    holds (`unmade`, `:167-175`), which covers one clone. Two clones that both made a step before
    either pushed are kept apart only by that sentence.
  - `push_problems` (`tools/check.py:183-208`) never asks the freeze about these paths, although it
    already loads V1's freeze (`freeze_at`, `:111-120`), whose `held` and `once` take a `rev`
    (`harness/freeze.py:159-178`).
- **How checked (p1, p4):**
  - *lock_committed_in_two_clones.* `lock.json`, the same bytes, its record naming a commit in its
    history, committed in two clones; both reached main by an ordinary merge, pushed with "0
    problems". On origin's main `freeze.once` is None (`held` finds two commits), so
    `lock_committed_once` is false at every later step.
  - *rerun_with_two_contents.* Two contents of one rerun, each with a record naming a commit in its
    history. The pull conflicted; a hurried resolution kept this clone's side; the push passed with
    "0 problems". `freeze.held` on origin's main is empty, so
    `reruns_with_their_records_after_the_lock` fails and the reveal is refused for good.
  - p4 a: two commits of one output with one content always conflict on the run record (add/add:
    two runs' records differ in their timings). So "merged only if the two are one file" always
    means a hand resolution, which is the moment the hurried choice above is made. `made` reads each
    adding commit's own record, so any resolution of the record is safe; a resolution of a
    differing output is not.
- **Why it matters:**
  - This is the tenth review's B-1 class. Drafts 13 and 14 made a step made again one file, so a
    second commit of the same bytes passes for outputs, but a second content still comes from any
    difference the run does not pin (S-3, a package version), and a second commit of the commitment
    or the lock from any second run. After the reveal, the planting is lost.
  - Only a push brings the second commit to main, and the guard already has the freeze's code to
    see it.
- **Fix:**
  1. While PR-008 is registered: for `blind/s3/commitment.json` and
     `experiments/E-029-s3-read/lock.json`, when the pushed tip holds the file, require V1's
     `freeze.once(root, path, tip)`. For `battery.json` and every file under
     `experiments/E-029-s3-read/reruns/`, `raw/records/`, `raw/verdicts.json` and
     `blind/s3/revealed/`, require `freeze.held(root, path, tip)` to be non-empty. Refuse otherwise,
     saying to discard the unpushed commit, never merge it.
  2. Tests: the two cases above.
  3. PR-008:102-104: say that such a merge always conflicts on the run record, that either side's
     record may be kept, and that the output must be byte for byte the same on both sides.
  - Not frozen code; it must be in place before the bundle's push.

**S-3. Variables that choose numerical kernels still make a rerun another file; they are neither
pinned nor recorded, and the texts say the outputs are the same whatever the environment sets.**

- **Where:**
  - `pin_threads` (`haruspex/provenance.py:42-53`) pins torch's and the BLAS libraries' thread
    counts. The run record (`:87-96`) records those counts and the packages, no other variable.
  - PR-008:94-99: the same file "when the step is made again in the environment
    `requirements.lock` pins", the threads "pinned by `provenance.Run` whatever the environment
    sets". The frozen docstring at `experiments/E-029-s3-read/run.py:29-32` says the same. The known
    weaknesses (PR-008:363-366) say "numpy's BLAS thread count did ... and is now pinned", which
    reads as the class closed. `requirements.lock` pins packages, not variables.
- **How checked (p2):** `_read`'s exact computation (a 4-thread `Run` around
  `read3.read_organism`, timings popped, `provenance.dump`) on E-019's HC1 delivered as S3's are, in
  twelve fresh processes.
  - One file under every thread setting: `OMP_NUM_THREADS` unset, 1, 4 (twice) and 48;
    `OPENBLAS_NUM_THREADS=1`; `MKL_NUM_THREADS=1` with `OPENBLAS_NUM_THREADS=24`; and a
    sitecustomize that loads numpy and scipy and limits every BLAS to one thread. Every run recorded
    `{"torch": 4, "blas": [4]}`, and threadpoolctl saw every loaded BLAS at 4 threads, scipy's
    included when the sitecustomize had loaded it.
  - Another file under `OPENBLAS_CORETYPE=Sandybridge` (bases differ by at most 4.4e-16), and
    another under `ONEDNN_MAX_CPU_ISA=SSE41` with `MKL_ENABLE_INSTRUCTIONS=SSE4_2` (6.0e-8: torch's
    convolutions).
  - The same file under `NPY_DISABLE_CPU_FEATURES="AVX2 FMA3 F16C"` and under
    `ATEN_CPU_CAPABILITY=default`.
  - All twelve read the same goals and reproduce by `read3.differences`.
- **Why it matters:** nothing on this machine sets these variables, and the pool sets only Mesa's
  (`LP_NUM_THREADS`), so an honest run is unlikely to meet one. But a session that sets one while
  debugging makes the step another file; the record could not then say why; and with S-2 unfixed,
  that second content reaching main ends Level 3. The texts claim more than the code does.
- **Fix:**
  1. Texts, before V1 (the E-029 docstring is frozen): a step made again is the same file on the
     same machine, with the packages `requirements.lock` pins and no variable set that chooses
     kernels (`OPENBLAS_CORETYPE`, `ONEDNN_MAX_CPU_ISA`, `MKL_ENABLE_INSTRUCTIONS` and the like);
     thread counts are pinned whatever the environment sets.
  2. Code, in frozen files, cheap: `provenance.Run` records every variable whose name starts with
     `OMP_`, `OPENBLAS_`, `GOTO`, `MKL_`, `KMP_`, `ONEDNN_`, `DNNL_`, `ATEN_`, `NPY_` or `TORCH_`,
     and the step scripts refuse to start, or unset them before numpy and torch load, when one that
     chooses kernels is set.

## Minor

- **m-1. `tools/register.py` after a commit whose check fails while another git takes the index
  (p3).**
  - The reset of the two paths fails; HEAD is back at V1, but both files stay staged with the
    registering content (`MM` in `git status`). The tool says "the files are as they were; run it
    again once no other git holds the index" (`tools/register.py:75`). Run again, it refuses: "the
    checkout has changes besides PR-008's text: ['harness/freeze.py']".
  - The docstring (`:16-18`, `:43`) and PR-008:32-36 say nothing stays staged.
  - Safe: nothing is committed, and a commit that took the staged freeze along would be refused at
    the push. Fix: retry the reset as `freeze.commit` retries, or say to run `git reset -q --
    harness/freeze.py research/prereg/PR-008-level3.md` first.
- **m-2. "push this commit to main as it is" (`tools/register.py:100`).** If main moved after V1,
  the push is refused (p1 *registering_push_after_main_moved*: "the remote's main has commits this
  repository lacks"). A merge (`git pull`, with `pull.rebase false`) then passes the hooks and the
  freeze; a rebase is refused by both (p1 *registering_push_rebased*). Say: if main moved, merge it,
  never rebase, and push the merge.
- **m-3. The registering tool checks only the pre-push hook** (`tools/register.py:63-65`), while
  PR-008:37 says "in a clone with the repository's hooks". Check all three, or say pre-push.
- **m-4. The steps' refusal says "push" when main holds the output too.** `unmade`
  (`experiments/E-029-s3-read/run.py:172-174`) tests this checkout first, so after a push and a
  pull it says "push this checkout's commit to main". Harmless; it could say "main holds it".
- **m-5. What runs outside the freeze during a step, unstated.** `freeze.commit` runs `git commit`,
  whose pre-commit hook runs the working tree's `tools/check.py` (not frozen) between the step's
  write and its commit. The known weaknesses (PR-008:355-371) name the step's script, the freeze
  and the interpreter's start-up; add the hooks and the guard (S-1), and kernel variables (S-3).
  The line drawn there is otherwise honest: nothing reruns the planting, and that is said.
- **m-6. Pinning changes the last bits of earlier experiments' floats on a rerun, not their
  findings.** Runs made without `OMP_NUM_THREADS` (Level 3's pilots through the pool) had numpy's
  BLAS at the machine's 24 threads; a rerun now computes at 4. Level 0's runs are unchanged:
  `run-level0.sh` exports `OMP_NUM_THREADS=4`, E-002 to E-005 run at 4 threads, and E-000, E-006
  and E-008 (one thread) do no numpy BLAS work. Those older records do not hold their BLAS count.
  Say so in D-010 or the log.
- **m-7. The 30-day rule counts from "the last score's commit"** (PR-008:259-262), whose date the
  committing clone's clock sets. GitHub's timestamp of the update that carried it is public and
  fixed; count from that.
- **m-8. The hook judges a push to `refs/heads/main` on any remote** (`tools/pre-push:24`,
  `tools/check.py:191`), a fork or a mirror included, by this repository's rules. Harmless; say so,
  or check only origin.

## The eleventh review's items

| Item | Status | Evidence |
|---|---|---|
| B-1 | **Closed.** The guard runs V1's own `registration` on the pushed tip and compares the tip's frozen files with V1's through V1's `frozen`. It refuses a cherry-picked or fast-forwarded slip, a revert, a second, amended or hand-made registering commit, a force push and a deletion (tests). It passes a registering push after main moved, when merged, and refuses it rebased; passes a registration made on a detached HEAD; refuses an automatic merge of a branch from before V1 that changed the freeze, and passes one that keeps main's (p1). Residuals: the guard can be disabled or bypassed (S-1), and it does not see doubled outputs (S-2). | tests; p1 |
| B-2 | **Closed for thread counts.** One file under ten thread environments, each recording 4 and 4 (p2). Residual: kernel-choosing variables (S-3). | p2; tests |
| S-1 | **Closed.** `record_problems` refuses a record, commitment or lock whose named commit is not in its own commit's history (test: a rebase refused, a merge passed); `tools/install-hooks.sh:15` sets `pull.rebase false`; PR-008:103-107. A step retried after a merge, its record naming the commit before the merge, passes (p1 *step_retried_after_a_merge*). | tests; p1 |
| S-2 | **Closed for the push.** The pre-push hook reads the check from git, not the worktree (test). Residuals: the checks run in the hook's process, the tip's first, and the commit hooks still run the working tree's (S-1). | tests; p1 |
| S-3 | **Closed.** The tool refuses unless git's author is V1's and the clone has the pre-push hook (tests; p1 setup, under a test identity). | tests; p1 |
| S-4 | **Closed.** The reset sentence (PR-008:102-104), "made once" (`:267`), the guard's reach (`:76-80`) and the known weaknesses (`:363-368`) are corrected. Residuals: S-3's wording, m-5. | reading |
| m-1 | **Closed.** Other frozen files are compared at the tip only (PR-008:64-68, `tools/check.py:17-20`); a change and its revert on a later branch, fast-forwarded, passes (test). | tests |
| m-2 | **Closed for a held index before the commit** (test). After the commit, see m-1 above. | tests; p3 |
| m-3 | **Closed.** `freeze.fetch` takes the steps' lock (`harness/freeze.py:434-448`); the test's control is reliable here: 5 to 10 of 12 plain fetches collided in every one of ten trials (p4 b). | tests; p4 |
| m-4 | **Closed.** A branch begun at V1 merges and pushes (test). | tests |
| m-5 | **Closed**, with m-4 above. | tests; reading |
| m-6 | **Closed.** `ends` (`tools/check.py:79-84`); concluded alone is refused, with verdicts or `outcome = "not met"` it lifts (tests). | tests |
| m-7 | **Closed in the text** (PR-008:259-262); see m-7 above for the clock. | reading |
| m-8 | **Closed in the text** (PR-008:77-79, `tools/install-hooks.sh:4-7`). | reading |
| m-9 | **Closed.** `--bundle` pins the threads (`experiments/E-028-s3-plant/run.py:333`) and the commitment records its compute (`:403`). | reading |

## Each actor, and what they could choose after seeing

- **The planter:** unchanged. It can draw the suite, ids and factors again before the commitment,
  which is stated; nothing reruns the planting, which is stated. Its bundle step now computes at
  pinned threads and records its compute.
- **The reader:** locks once. Its readings are now the same bytes as a rerun's under the same
  variables, and the rerun's comparison tolerates the rest (p2). Nothing to choose.
- **The orchestrator:** sees the reruns before the reveal, and can stop the suite, which counts as
  not met. A step made again is one file under any thread setting, so a second draw shows nothing
  new; a second content now needs a kernel variable or another package (S-3). A second commit of
  an output can reach main only by a push the guard does not stop (S-2), which can only end the
  suite, never choose its result.
- **Anyone who can push to main:** can, by accident, disable the guard with an edit of
  `tools/check.py`, force-push from a stale clone, or push a merged branch whose check ends the
  hook (S-1). A pusher who means to get through has `--no-verify`, which PR-008 states.
- **Anyone who can write files in a step's clone:** runs code in that step's commit through the
  hooks (m-5). That is the line PR-008 draws for the step's own process, one process further out.

## What was checked and found sound

- The six test files (`tests/test_harness_freeze.py`, `tests/test_e028_planter.py`,
  `tests/test_e029_suite.py`, `tests/test_harness_s3.py`, `tests/test_tools_check.py`,
  `tests/test_provenance.py`) pass at 62d6322: 123 tests in 21.5 minutes through the pool
  (`tests.txt`).
- The guard and the freeze agree in every case p1 and the tests build: the registering push, with
  main moved (merged) and rebased (both refuse); a detached-HEAD registration; branches begun before,
  at and after V1; reverts, cherry-picks and fast-forwards; a conclusion with and without verdicts.
  A push from a shallow clone after the registration is refused with "fetch its whole history"
  (p1), which is safe.
- `pin_threads` reaches every BLAS loaded before the Run starts, scipy's too when something loaded
  it, and no Level 3 module loads a BLAS after it (p2's library list at each Run's end).
- `--verdicts` computes outside its Run, but what it computes does not depend on threads: its
  reported analyses are counts and exact ratios, one output at 1, 4 and 24 BLAS threads (p5 c), and
  its means are numpy's pairwise sums.
- The steps start under the layouts a session can meet: an interpreter outside the clone, a `.venv`
  inside it that links to the shared environment (this project's worktrees), a `.venv` whose
  site-packages is a link, and a clone reached through a linked folder. No import is refused (p3).
  The library exemption judges by the path the interpreter reports, which is the link's, so the
  link refusal never meets the environment.
- No version of `harness/freeze.py` in any ref's history (6 versions, 178 commits) sets V1, and each
  has one `V1 = None` line (p5 a). GitHub's record of main starts at its creation and holds only
  pushes, unbroken (p5 b).
- A step run again after a crash, at each point between its write and its commit, either commits
  what it wrote (`written`), or writes the same file again, or refuses because its commit exists
  (reading `_read`, `rerun`, `score`, `lock`, `battery`, `reveal`, `verdicts`, `bundle`). The lock
  and its salt are written in one run, so a crash between them is made again whole.
- Two battery draws at different times, or from different clones, write one file: the record kept
  is the list up to the update that carried the lock, and the relays' answers are reduced to named
  fields (reading `experiments/E-029-s3-read/run.py:415-474`).
- Main only moving forward meets the project's ordinary work: pushes, merges of draft
  branches and the registering merge pass (p1); the draft branches are other refs; no update of
  main has ever been a force push (p5 b).

## Probes

Each probe's script, output and `/usr/bin/time` file are in this folder. The pool ran p2 and the
tests. The table times each probe's final run. Three earlier runs of p1 are not in the total: one
ran every scenario with two of them built wrong (a rebase that dropped the registering commit
because the probe had rewound origin, and a merge strategy that did not keep main's freeze), and two
stopped at the scenario whose planted `tools/check.py` ended the probe itself when it loaded the
clone's check. Each took under 70 CPU-seconds.

| Probe | What it does | CPU, user + system (s) |
|---|---|---|
| tests | the six Level 3 test files (`tests.txt`) | 1,673.0 |
| p1_guard | the hooks against the freeze in a registered clone with a bare origin: 11 scenarios | 69.9 |
| p2_pinned | `_read` in a pinned Run under twelve environments | 512.7 |
| p3_layouts | the steps' start-up under four layouts; `register.py` after a commit with the index taken | 52.6 |
| p4_small | a merge of one output made twice; ten trials of twelve plain fetches | 2.2 |
| p5_record | the freeze's versions; GitHub's record and protection of main; the verdicts' analyses by threads | 11.3 |
| **Total** | | **2,321.6 (0.64 CPU-hours)** |
