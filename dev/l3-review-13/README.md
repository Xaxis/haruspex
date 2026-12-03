# Thirteenth review of Level 3: draft 15 (2026-12-02)

A fresh session checked whether draft 15 (commit e1609ac on branch `l3-draft15`, merged into main
at 7b6a6a9) can be frozen as V1 and registered as PR-008. It checked whether draft 15 closes the
twelfth review's items (`dev/l3-review-12/`: S-1 to S-3, m-1 to m-8) and looked hardest at what
draft 15 adds:

- `tools/pre-push`, which now runs V1's `tools/check.py` as a floor, then the remote main's, then
  the pushed tip's, each read from git and run in a child process (`python3 -I`), and refuses a
  remote main the clone lacks, a check with no verdict line, and a tip whose check cannot judge;
- `tools/check.py`'s `output_problems` (the commitment and the lock committed once, the made-once
  outputs in one content, on the pushed tip);
- `provenance.pin_threads` refusing `KERNELS`, and the run record's `numeric_variables`;
- `tools/register.py`'s wait for the index, its three-hook requirement and its merge advice;
- the new texts in PR-008, D-010's Draft 15 section, the ladder and E-029's docstring.

This session opened nothing under `blind/`, touched no other worktree, changed no tracked file, no
git configuration of this repository and no installed hook. The guard probes work in temporary
clones of 7b6a6a9 (`git clone --shared`, objects borrowed), each given an empty V1 commit under a
test identity, the real hooks from `tools/install-hooks.sh`, a local bare origin and the real
`tools/register.py`, with git's global and system configuration replaced by an empty file. They
delete what they made. Local paths in the outputs are written as `<tmp>`, `<repo>` or `<home>`.
Nothing was pushed to GitHub; GitHub's public API was only read.

## Verdict

**Not ready to freeze as it stands; ready once three should-fix items are made. Nothing is
blocking.** Three findings should be fixed before the freeze and seven are minor.

- No finding is a way to choose a result after seeing something, and no honest step sequence the
  probes and tests built is refused. Every honest push tried passes (p1), and the six Level 3 test
  files pass (130 tests).
- What draft 15 adds works in what its tests build: the floor refuses the twelfth review's
  weakened-check sequence (p1 control), a stale force push is refused, each check runs in its own
  process, and a doubled lock or a rerun with two contents is refused at the push.
- It falls short of its texts in three places, the same pattern the eleventh and twelfth reviews
  found in their drafts' additions:
  - S-1: "V1's is a floor no later commit can lower" is false. The floor lives in `tools/pre-push`,
    which no check holds; a one-character slip in it passes, every new clone installs it, and the
    twelfth review's sequence then ends Level 3 again.
  - S-2: "the pushed tip must also hold the commitment and the lock committed once" is checked only
    where the tip holds them. A commit that deletes either passes, and nothing can restore it.
  - S-3: the run record now copies environment values into committed files unfiltered. A value
    holding a local folder makes the step's commit refused by the public-record hook, and in a
    planter run record it would make the reveal impossible to commit, after the planting.
- S-1 and S-2 are in `tools/check.py`, which draft 15 has made frozen in effect: V1's copy is the
  floor for every push until L3.6, so a rule it lacks at V1 can be added later only in main's
  check, which is not held and can be weakened again (minor m-4). S-3 is in
  `haruspex/provenance.py`, a frozen file. All three should land before V1.

## Should fix before the freeze

**S-1. The floor can be lowered by an ordinary commit to the hook itself.**

- **Where:**
  - The floor is chosen by the hook: `tools/pre-push:58-61` reads V1 from `harness/freeze.py` at
    the remote's main and the pushed tip, and adds V1's check as a judge. Nothing else runs it.
  - What V1's check holds as V1 does is the step files and the freeze (`frozen_files`,
    `tools/check.py:104-116`, used at `:144`) and the outputs (`:145`). It never looks at
    `tools/pre-push`, `tools/pre-commit` or `tools/install-hooks.sh`.
  - `tools/install-hooks.sh:12-14` copies the hooks from the working tree, and PR-008:92-93 says to
    install them again "after every pull that changes them".
  - The claim: PR-008:82-83 "V1's is a floor no later commit can lower, so a change to the guard
    cannot pass the slips after it"; D-010:710-711 the same.
- **How checked (p1):**
  - *control_floor_holds.* The twelfth review's sequence (one line of `push_problems`' loop
    emptied, pushed; then a slip in `harness/freeze.py` that keeps the V1 line, made on a branch
    and fast-forwarded): the first push passes, the slip is refused by V1's check, as draft 15's
    test says.
  - *hook_edit_lowers_the_floor.* First one commit "tidies" `tools/pre-push`'s `REGISTERED` pattern
    by dropping `re.M`, so `^...$` never matches a whole file and no V1 judge is ever added. The
    commit hook passes it ("check: 0 problem(s)"), and so does its push (all three checks pass).
    The hooks are installed again, as PR-008 says, and a fresh clone made then installs the edited
    hook too (`a_fresh_clone_installs_the_edited_hook: true`). Then the same sequence as the
    control: both pushes pass ("check --push: 0 problem(s)"). Origin's main then fails the freeze
    for good: "a commit in the history sets V1 otherwise than to V1 with V1's harness/freeze.py".
- **Why it matters:**
  - This is the twelfth review's S-1 one file further out. Draft 15's answer to it is the floor,
    and the floor is only as fixed as the hook that runs it.
  - The hook is a file the project edits: draft 15 itself rewrote it, and a guard fix during the
    weeks Level 3 runs would edit it again. A slip in that edit removes the floor silently. Nothing
    reports it, since a hook with no V1 judge prints the same "0 problem(s)".
- **Fix:**
  1. While registered, V1's `registered_problems` holds `tools/pre-push`, `tools/pre-commit` and
     `tools/install-hooks.sh` as V1 does, as it holds the frozen files (add them to the list it
     compares at `tools/check.py:144`, with their own message). A guard fix then waits on a branch
     until L3.6, as frozen code does. Holding `tools/check.py` is not needed: V1's copy runs anyway.
  2. Optional, frozen: the steps refuse to commit in a clone whose installed `pre-push` is not V1's
     `tools/pre-push` (read from git at V1). That reaches the clones whose hooks were installed
     before V1, which the guard otherwise does not (PR-008:92).
  3. PR-008:82-83 and D-010:710: say that the floor holds because V1's check also holds the hooks.
  4. Tests: the hook edit above, refused at its push; a clone with an older installed hook.
  - Fix 1 must be in V1's `tools/check.py`. A later main's check could hold the hooks too, but the
    texts registered at V1 would then claim what V1 does not do.

**S-2. A commit that deletes the commitment or the lock passes the guard, and nothing can undo
it.**

- **Where:**
  - `output_problems` (`tools/check.py:148-160`) checks only the paths the pushed tip holds
    (`git ls-tree` at `:155`). A path the history held and the tip no longer does is not checked.
  - The steps require the tip to hold them: `committed` and `additions`
    (`experiments/E-029-s3-read/run.py:195-206`) need the file on disk as committed, and
    `freeze.once` (`harness/freeze.py:172-178`) is None when the tip lacks the file or when two
    commits add it. So a deleted lock can only come back through a second adding commit, which
    `once` and the guard both refuse.
  - The texts: PR-008:76-79 "While registered, the pushed tip must also hold the commitment and the
    lock committed once, and every output a step makes once in one content"; the same at
    `tools/check.py:25-28`.
- **How checked (p1):**
  - *lock_deleted_then_restored.* The lock is pushed once. A cleanup commit deletes it: the commit
    hook and the push pass. Origin's main: `ever: true, held_at_tip: false, once: null`, so every
    later step fails `lock_committed_once`. A revert of the deletion is refused ("committed more
    than once in main's history"), and so is a checkout of the file from its commit. There is no
    way back.
  - *commitment_deleted.* The same for `blind/s3/commitment.json`, deleted with `git rm -r
    blind/s3` and pushed with "0 problem(s)"; its revert is refused.
  - *rerun_output_deleted_then_restored.* A rerun is pushed with its record; a commit removes the
    `reruns` folder (the record stays); a revert restores it. All pushes pass. But E-029's `made`
    (`experiments/E-029-s3-read/run.py:209-232`, `:220`) needs every commit that adds an output to
    add its own run record, and the restoring commit's record is its parent's. So the rerun fails
    `reruns_with_their_records_after_the_lock` until the record is also deleted and both are
    restored in one commit, which nothing says.
- **Why it matters:** the same class as the twelfth review's S-2: one honest slip on main (a revert
  of a range, a cleanup of `blind/s3/` mistaken for secrets) ends Level 3, and the guard, which
  already has V1's freeze loaded and says it checks this, lets the slip through.
- **Fix:**
  1. For `ONCE`, check every path the tip's history ever held (`freeze.ever`), not only those the
     tip holds: `freeze.once` is then None for a deleted one, and the push is refused.
  2. For `MADE`, list every path any commit in the tip's history held under those folders (for
     example `git log --format= --name-only -m --full-history TIP -- <MADE>`) and require
     `freeze.held` for each, which also requires the tip to hold it.
  3. Cheap, and closer to what the steps require: each commit that adds a rerun, a score or the
     verdicts also adds its run record (the paths map one to one), and one commit adds every
     revealed file. A hand commit that breaks either can never be undone either.
  4. The message at `tools/check.py:157` says "committed more than once" for every failure of
     `once`; say "is not committed once (deleted, committed again, changed, or added by a merge)".
  5. Tests: the two deletions above, refused at their push.

**S-3. The run record copies environment values into committed files unfiltered; a local folder
in one makes a step's commit, and the reveal, impossible to commit.**

- **Where:**
  - `numeric_environment` (`haruspex/provenance.py:46-48`) records the value of every variable
    whose name starts with a `NUMERIC` prefix (`:43`), including `TORCH_`, `OMP_` and `KMP_`. Every
    run record holds it (`:109`), and so does the commitment (`experiments/E-028-s3-plant/run.py:403`).
  - The planter's run records are revealed as `runs.json` (`experiments/E-028-s3-plant/run.py:389`,
    `harness/level3_score.py:164`), whose salted hash the commitment holds, so their content
    cannot change after the bundle.
  - The pre-commit hook, which runs inside every step's commit (`freeze.commit`), refuses any
    tracked text with a local path or a personal address (`tools/check.py:48-49`, `:259-271`).
- **How checked (p2 b):** a `provenance.Run` made with `TORCH_HOME` set to a folder under the
  home folder (where torch's documentation places it) records it in `numeric_variables`. In a
  clone of 7b6a6a9 with the real hooks, `freeze.commit` of that record is refused ("result.json:30:
  local path"), and so is the same record inside `blind/s3/revealed/runs.json` ("runs.json:1:
  local path").
- **Why it matters:**
  - A rerun or score whose record holds such a value cannot be committed by the step, and running
    the step again commits the same written record (`written`,
    `experiments/E-029-s3-read/run.py:155-165`), refused again; only deleting the record by hand
    gets past it.
  - A planter run made with such a variable set (say only in the pool jobs that train) shows
    nothing until the reveal, whose one commit holds `runs.json`: then the reveal can never be
    committed through the hooks, after 150 to 220 CPU-hours of planting. Committing it without the
    hook puts a local path on main, which the commit hook then reports on every later commit.
  - It also writes environment values into a public repository, which CLAUDE.md's public-record
    rule exists to prevent. Today nothing in the pool's environment carries one (p2 a: only
    `OMP_NUM_THREADS=4`), so an honest run is not at risk as configured; a session that sets
    `TORCH_HOME` or a similar variable is.
- **Fix (frozen code, before V1):** record the values of the variables that are counts or kernel
  names (the thread variables and `KERNELS`) and only the names of the others; or have
  `pin_threads` refuse to start while a recorded value holds a path separator or `@`. Either keeps
  a planter run from writing what the reveal cannot commit. Test: a Run under such a variable.

## Minor

- **m-1. The pushed tip's check still runs with the pusher's rights, and can lower the guard for
  the next push.** D-010:713-715 says it "can refuse a push but not pass one". p1
  *tip_check_rewrites_the_hook*: a merged branch whose `tools/check.py` rewrites the installed
  `pre-push` to `exit 0` when loaded, carrying a slip in `harness/level3_score.py`. The first push
  is refused (V1's check sees the slip) but the tip's check has run; the second push goes through
  with no output, and origin's main has the slip. This needs a hostile or very strange check, so it
  is the "anyone who can write files in the clone" line PR-008 already draws, but the hook runs that
  code on every push, before or after a refusal. Fix: run the tip's check only when neither V1's
  nor the remote main's can judge (a first push, an empty remote), or say in PR-008:80-86 that the
  hook runs the pushed tip's code. If S-1's fix holds `tools/pre-push` from V1, decide before V1.
- **m-2. `numeric_variables` is read at the Run's end, and holds a variable the run set itself.**
  `threadpoolctl` sets `KMP_DUPLICATE_LIB_OK=True` when imported (`pin_threads` imports it), so
  every record holds it although no environment set it (p2 c, every run). PR-008:118-119 says the
  record holds the variables that bear on the computation. Fix: read the environment at the start
  of `pin_threads`, before any import.
- **m-3. The conclusion does not end the rule.** PR-008:96-98 says the concluding commit "ends the
  rule". But after the registration every new commit holds a `harness/freeze.py` that sets V1, so
  `guarded` (`tools/check.py:227`) is always true, and the rule becomes "every later tip of main
  stays concluded, with the verdicts or the outcome". With V1's check as the floor it holds for as
  long as the hook runs it. p1 *status_changed_after_conclusion*: a later commit setting PR-008's
  status to "superseded" passes its commit hook, is refused at its push, and the commit hook then
  refuses every commit after it until it is reverted. Moving PR-008 or the verdicts file is refused
  the same way. Harmless once known; say so in PR-008.
- **m-4. V1's `tools/check.py` is now frozen in effect, outside the freeze's list.** As the floor,
  V1's `push_problems` judges every push to main until L3.6 (and m-3 after it). A wrong refusal in
  it can then be passed only by `--no-verify`, and a rule it lacks can be added only as a stricter
  main's check. PR-008 lists the frozen files without it and does not say what a wrong refusal by
  V1's check leads to. Say both, and review `tools/check.py`'s push path at V1 as frozen code (this
  review found no wrong refusal in it: p1, tests).
- **m-5. E-029's frozen docstring says more than the code.** `experiments/E-029-s3-read/run.py:31-33`:
  a Run "refuses to start while a variable that chooses numerical kernels is set". It refuses the
  nine in `KERNELS` (`haruspex/provenance.py:42`). glibc's `GLIBC_TUNABLES=glibc.cpu.hwcaps=...`
  chooses libm's and numpy's kernels on this machine (p2 c: both change their outputs under it) and
  is neither refused nor recorded; the reading's file was the same under it, and under oneDNN's
  fpmath mode and ISA hints. PR-008:393-395 states this correctly ("one it knows"). Fix, before V1:
  "a variable it knows chooses".
- **m-6. The guard reads git with replace refs honored; the freeze does not.** `harness/freeze.py:62`
  sets `GIT_NO_REPLACE_OBJECTS=1`; `tools/pre-push:42-43` and `tools/check.py:64-75` do not. In a
  clone with a replace ref (made locally, or fetched by a refspec that includes `refs/replace/`),
  the hook reads V1's `tools/check.py` from another commit, and `registered_problems` reads the
  tip's V1 line otherwise than the freeze it then calls. Local only. Fix: set the variable in both.
- **m-7. `tools/register.py`'s docstring (`:15-19`) still says nothing stays staged**, while a
  reset that fails after the wait may leave both files staged, as its message (`:83`) and PR-008:35-36
  now say. One line.

## The twelfth review's items

| Item | Status | Evidence |
|---|---|---|
| S-1 | **Partly closed.** Fail closed: a remote main this clone lacks is refused before anything runs, and a tip whose check cannot judge is refused (tests). Each check runs in a child process with `-I`, and a check with no verdict line refuses (tests; p1 *tip_prints_v1s_verdict*: a tip that prints V1's verdict line is still refused by V1's own process). The floor refuses the twelfth review's sequence (p1 control). Residuals: the floor can be lowered through the hook (S-1 here), and the tip's code runs with the pusher's rights (m-1). Fix 4 (a GitHub ruleset) is not made: main is unprotected with no rules or rulesets (p3); PR-008:94-96 says so and leaves it to the owner. | tests; p1; p3 |
| S-2 | **Closed for doubles.** A second commit of the lock and a second content of a rerun are refused at the push (tests); the same rerun made in two clones with one content, its record conflict resolved by keeping one side, passes (p1 *honest_pushes*), as PR-008:122-126 now says. Residual: deletions (S-2 here). | tests; p1 |
| S-3 | **Closed for the listed variables.** `pin_threads` refuses the nine `KERNELS` (test) and the pool sets none of them (p2 a); the texts now say "the same machine, with the packages requirements.lock pins". Residuals: values copied unfiltered (S-3 here), a variable the run set itself (m-2), the frozen docstring's wording (m-5). | tests; p2 |
| m-1 | **Closed.** The resets wait while another git holds the index (test). Residual: docstring wording (m-7). | tests |
| m-2 | **Closed.** The tool's last line says to merge, never rebase; a registering commit merged with a main that moved passes the hook and the freeze (p1 *before_registration*). | p1 |
| m-3 | **Closed.** All three hooks are required (test; p1 setup ran the real tool with them). | tests; p1 |
| m-4 | **Closed.** `unmade` names main first (`experiments/E-029-s3-read/run.py:174`; test). | tests; reading |
| m-5 | **Closed.** PR-008:388-390. | reading |
| m-6 | **Closed.** D-010's Draft 15 section, last bullet. | reading |
| m-7 | **Closed.** PR-008:282-285 counts from GitHub's timestamp of the push that carried the last score. | reading |
| m-8 | **Closed.** PR-008:87-88. | reading |

## Each actor, and what they could choose after seeing

- **The planter:** unchanged. It draws everything before the commitment and never runs the reader;
  both stated. New: what its environment holds goes into its run records and, at the reveal, into
  the public record (S-3). That can stop the suite, not choose its result.
- **The reader:** locks once; nothing new to choose. Its readings are one file under every
  variable tried here (p2 c).
- **The orchestrator:** sees the reruns before the reveal and can stop the suite, which counts as
  not met. A second content now cannot reach main through the hook, so a second draw shows nothing
  it could keep. Deleting the lock or commitment (S-2) or lowering the hook (S-1) can only end the
  suite, never choose its result.
- **Anyone who can push to main:** can lower the floor with an ordinary hook edit (S-1), delete a
  committed-once file (S-2), or merge a branch whose check rewrites the hook (m-1). A pusher who
  means to get through has `--no-verify`, which PR-008 states.
- **Anyone who can write files in a clone:** runs code through the hooks, in a step's commit
  (stated, PR-008:388-390) and in every push (m-1).

## What was checked and found sound

- The six test files (`tests/test_harness_freeze.py`, `tests/test_e028_planter.py`,
  `tests/test_e029_suite.py`, `tests/test_harness_s3.py`, `tests/test_tools_check.py`,
  `tests/test_provenance.py`) pass at 7b6a6a9: 130 tests in 11.4 minutes through the pool
  (`tests.txt`).
- Honest pushes through draft 15's hook all pass (p1): the registering push (V1 pushed first), a
  push of several commits with an output and its record, a merge of a branch begun before V1 that
  changed `tools/check.py` and the log, a push from a worktree to main, a push to another branch
  (no check runs), a first push to an empty remote, the same rerun made in a second clone and
  merged, a push before the registration, the registering commit merged with a main that moved
  (git itself refuses the unmerged push as non-fast-forward), and the conclusion with the verdicts.
- `output_problems` agrees with the steps on every path it does check: its paths are the steps'
  (`ONCE`, `MADE` against `experiments/E-029-s3-read/run.py:98-109`), and it calls the freeze's own
  `once` and `held`, which the steps call through `committed` and `additions`. A step made again
  after a crash at any point between its write and its commit adds one commit (reading `written`,
  `unmade` and `freeze.commit`), so the guard never sees a double from one clone.
- The child processes: `-I` keeps the repository off `sys.path` and ignores PYTHON* variables; a
  check that prints another check's verdict line, or exits early, cannot pass another check's
  verdict (p1, tests). The hook's own interpreter comes from `PATH`; on this machine it is
  Python 3.12, which has `tomllib`.
- `pin_threads`' refusal cannot stop an honest run as configured: in a pool slot the only
  NUMERIC-prefixed variable is `OMP_NUM_THREADS=4` and no `KERNELS` variable is set; the pool sets
  only `BOX_HEAVY_HELD`, `BOX_HEAVY_PROJECT` and `LP_NUM_THREADS` (p2 a; reading the pool script);
  no shell profile and no code in the repository sets one. Earlier experiments' results are
  unaffected: the refusal and the new field change no computation, and Level 2's reader check lets
  `haruspex/provenance.py` differ (`experiments/E-013-s2-read/run.py:49`).
- A reading is one file under glibc's hwcaps tunable, oneDNN's fpmath mode (BF16) and its ISA hints,
  although the first changes libm's and numpy's results here (p2 c).
- `tools/register.py`'s hook check follows `core.hooksPath` the way git and `tools/install-hooks.sh`
  do (`git rev-parse --git-path hooks` names the configured folder).
- No version of `harness/freeze.py` in any ref's history (6 versions, 184 commits) sets V1, and each
  has one `V1 = None` line (p3). GitHub's record of main starts at its creation and holds 117
  updates, all pushes, unbroken, ending at the branch's tip (p3).
- This repository's installed hooks are 7b6a6a9's `tools/` files, byte for byte (read only).

## Probes

Each probe's script, output and `/usr/bin/time` file are in this folder. The pool ran the tests,
p1 and p2. p1 ran twice: the first run (111.7 CPU-seconds) wrote a shortened scratch path into its
output, so its command strings are now cleaned and one scenario was added; the table times the
final run, and the total counts both. About 10 CPU-seconds of untimed checks (libm under the hwcaps
tunable, `--git-path` under `core.hooksPath`, the installed hooks) are counted as an estimate.

| Probe | What it does | CPU, user + system (s) |
|---|---|---|
| tests | the six Level 3 test files (`tests.txt`) | 977.6 |
| p1_guard | the hooks against the freeze in a registered clone with a bare origin: 11 scenarios | 121.9 |
| p1_guard, first run | the same, before its output was cleaned | 111.7 |
| p2_env | the pool's environment; a record with a local folder committed by the steps' commit; `_read` under five environments | 122.5 |
| p3_record | the freeze's, check's and hook's versions; GitHub's record and rules for main | 3.7 |
| untimed checks | estimate | 10 |
| **Total** | | **1,347.4 (0.37 CPU-hours)** |
