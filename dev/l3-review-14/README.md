# Fourteenth review of Level 3: draft 16 (2026-12-02)

A fresh session checked whether draft 16 (commit d1f1b0f on branch `l3-draft16`, merged into main
at 4c9e5bf) can be frozen as V1 and registered as PR-008. It checked whether draft 16 closes the
thirteenth review's items (`dev/l3-review-13/`: S-1 to S-3, m-1 to m-7) and looked hardest at what
draft 16 adds:

- `freeze.hooks_problems` and the refusal in `freeze.commit` (frozen code);
- `tools/check.py` holding `tools/pre-push`, `tools/pre-commit` and `tools/install-hooks.sh` as V1
  does, at the commit hook and the push;
- `freeze.held` refusing a removed file, `freeze.recorded`, E-029's `made` and `record_of`, and
  `output_problems` reading every path the tip's history ever held, with the record pairing and the
  reveal rule;
- `provenance.numeric_environment` (a count's value, only the name of any other variable, read
  before `pin_threads`);
- replace refs ignored in `tools/check.py` and `tools/pre-push`;
- the new texts in PR-008, D-010's Draft 16 section, the ladder note and the docstrings.

This session opened nothing under `blind/`, touched no other worktree, changed no tracked file, no
git configuration of this repository and no installed hook (it only read the shared hooks folder to
compare it with the drafts' files). The probes work in temporary clones of 4c9e5bf (`git clone
--shared`, objects borrowed), each given an empty V1 commit under a test identity, the real hooks
from `tools/install-hooks.sh`, a local bare origin and the real `tools/register.py`, with git's
global and system configuration replaced by an empty file (`common.py`). Each probe deletes what
it made. Local paths in the outputs are written as `<tmp>`, `<repo>`, `<venv>` or `<home>`. Nothing
was pushed to GitHub.

## Verdict

**Not ready to freeze as it stands; ready once two should-fix items are made. Nothing is
blocking.** Two findings should be fixed before the freeze and three are minor.

- No finding is a way to choose a result after seeing something. Draft 16 adds refusals only, and
  no new point where an actor chooses.
- No honest step sequence the probes built is refused. A whole Level 3 record made the way the
  steps make it passes every push through the real hooks (p2: 18 pushes after the registration,
  with two clones making the battery, reruns, the reveal and scores twice and merging, an octopus
  merge, a criss-cross merge, branches begun before any output merged both ways, a step whose
  commit was refused and made again, the conclusion and a push after it). The freeze then reads
  every output as `made` needs it. At full size (274 commits, 81 outputs) the push check takes 26
  seconds. The six Level 3 test files pass (137 tests).
- What draft 16 adds works where its tests reach: the hook edit of the thirteenth review is refused
  at the commit and the push, a removed lock or output is refused, environment values with a local
  folder or an address are no longer written, and replace refs no longer change what the guard
  reads.
- Again the newest mechanism does less than its texts say, in two places:
  - S-1: `hooks_problems` compares the hooks' bytes only. A pre-push that is V1's byte for byte but
    not executable passes it, git skips it, and a slip pushed from that clone ends Level 3.
  - S-2: the floor holds only in a clone whose installed pre-push is V1's, and `hooks_problems`
    looks only in clones where a step commits. The checkout that pushes everything else to main is
    never checked, its hooks folder is shared by every worktree, and D-010 tells a guard fix to wait
    on a branch. A branch's hooks installed in a worktree, after an ordinary commit to
    `tools/check.py` (which nothing holds), let a cleanup that removes the lock through.
- S-1 is in `harness/freeze.py`, a frozen file. S-2's fixes are in `tools/check.py` (whose V1 copy is
  the floor), `tools/install-hooks.sh` (held as V1 does) and PR-008's text. All should land before V1.

## Should fix before the freeze

**S-1. A pre-push that git does not run passes the steps' hook check.**

- **Where:** `hooks_problems` (`harness/freeze.py:471-482`) requires each hook to be a file whose
  bytes are V1's (`:480`). git runs a hook only if it is executable; otherwise it prints a hint and
  goes on. `freeze.commit` refuses on that check alone (`:490-492`), with the message "so its pushes
  would not be judged as PR-008 says". `tools/register.py:66-69` compares bytes only too. The claim:
  PR-008:87-88 "a step refuses to commit in a clone whose installed hooks are not V1's"; D-010:760-761.
- **How checked (p1 `pre_push_not_executable`):** a fresh clone with the hooks installed at main,
  then `pre-push` set to mode 644. `hooks_problems` is empty and a step's commit goes through. A slip
  in `harness/freeze.py` that keeps the V1 line, committed without the commit hook and pushed: the
  push goes through, git printing only "hint: The '.git/hooks/pre-push' hook was ignored because
  it's not set as executable." Origin's main then fails the registration for good ("a commit in the
  history sets V1 otherwise than to V1 with V1's harness/freeze.py").
- **Why it matters:** the check exists to tell a clone whose pushes are judged from one whose pushes
  are not, and here it says the wrong thing in frozen code. A hook loses its mode when it is copied
  by a tool that writes the file rather than copying it (an editor, a script's `write_bytes`, an
  archive), or on a mount that forbids execution. Unlikely, but this file cannot change after V1.
- **Fix (frozen code, before V1):** in `hooks_problems`, also list a hook that is not executable
  (`os.access(folder / hook, os.X_OK)`), and say "not V1's or not executable" in `freeze.commit`'s
  message; the same in `tools/register.py`'s hook check. Test: a hook with V1's bytes and mode 644
  is listed.

**S-2. The floor reaches only clones where a step commits; the checkout that pushes everything else
shares its hooks with every worktree, and nothing holds `tools/check.py`.**

- **Where:**
  - The floor is V1's check, which only V1's installed pre-push runs (`tools/pre-push:84-87`).
  - `hooks_problems` runs only inside `freeze.commit`, that is, in a clone where an E-028 or E-029
    step commits. PR-008:116-117 has each step run in a full clone of its own, so the owner's
    checkout, where the log, findings and other work are committed and pushed during Level 3, never
    runs it.
  - `tools/install-hooks.sh:9-14` copies the hooks from the working tree of whatever branch is
    checked out, into the folder every worktree of the clone shares (its header says so, `:2`).
  - D-010:761-762 "A guard fix now waits on a branch until L3.6, as frozen code does."
  - `tools/check.py` is not held (PR-008:94), so the remote main's check, the second judge, can be
    weakened by an ordinary commit that every check passes.
  - The claims: PR-008:85-86 "V1's is a floor, so a change to the guard cannot pass the slips after
    it"; `tools/pre-push:26-29`; PR-008:102-103 lists "a clone whose installed hooks are not V1's
    (where the steps refuse to commit)" among what the guard does not reach, which reads as if such
    a clone were caught.
- **How checked (p1 `hooks_folder_shared_with_a_branch_worktree`):** a registered clone with the
  lock on main.
  1. A commit to `tools/check.py` on main that drops the call to `output_problems` ("a
     refactoring"): its commit hook and its push pass, since V1's check does not hold that file.
  2. Control: with V1's hooks installed, a cleanup that removes the lock is refused by V1's floor.
  3. A guard fix on a branch, in a worktree of the same clone (the thirteenth review's slip in
     `tools/pre-push`'s V1 pattern), and `sh tools/install-hooks.sh` run in that worktree to try it.
     The main worktree's hooks are now the branch's. A step there refuses to commit, correctly.
  4. The same cleanup, committed and pushed from the main worktree: it goes through
     ("check --push: 0 problem(s)"). Origin's main: `lock.json` ever held, `once` None, so every later
     step fails `lock_committed_once`, and no commit can bring it back.
  By reading, a hook edit with a slip that skips every check (for example a typo in the
  `refs/heads/main` test at `tools/pre-push:77`) needs no step 1: no update is then a push to main,
  so no check runs, nothing refuses, and no "check --push" line is printed (`:106-113`).
- **Why it matters:**
  - The thirteenth review's S-1 fix 2 was meant to reach clones with stale hooks. It reaches step
    clones only, while the pushes that carry most commits to main during the weeks Level 3 runs come
    from a checkout where several sessions share one hooks folder, and where D-010 now sends guard
    fixes to wait on a branch. Installing a branch's hooks to try them is what a developer of a hook
    does.
  - Each slip alone is ordinary: an unheld file refactored, a hook tried from a branch, a cleanup.
    Together they end Level 3, and nothing reports it before the push.
- **Fix:**
  1. In V1's `tools/check.py`, have `frozen_problems` (the commit and merge-commit hook on main,
     `:204-223`) also refuse while V1's `freeze.hooks_problems` lists any hook of this clone, so every
     clone that commits on main finds a hook that is not V1's, not only step clones. It runs V1's
     freeze already (`:215`).
  2. In `tools/install-hooks.sh` (held as V1 does): once main's `harness/freeze.py` sets V1, refuse
     to install a hook whose file differs from V1's (`git show "$V1:tools/pre-push" | cmp -s -
     "$root/tools/pre-push"`), saying to try a hook change in a scratch clone of its own.
  3. PR-008:85-88 and 100-103, D-010:761-762 and `tools/pre-push:26-29`: the floor holds where V1's
     hooks are installed and executable; hooks are installed only from main, never from a branch, in
     any clone or worktree that pushes main; the hooks folder is shared by every worktree of a clone;
     a guard fix is tried in a scratch clone of its own.
  4. Optional: hold `tools/check.py` as V1 does too, so that the remote main's check is V1's even
     where the local hook is not. It costs every fix to the public-record check until L3.6, so it is
     the owner's trade-off; the texts should say which was chosen.
  5. Tests: the commit hook on main refuses in a clone whose pre-push is a branch's; the install
     script refuses a changed hook once registered.

## Minor

- **m-1. The push check pairs an output with its run record by path only; `made` also needs the
  record's content.** `output_problems` asks `freeze.recorded` (`harness/freeze.py:185-195`), which
  compares blobs, whether each adding commit adds the record (`tools/check.py:194-195`). E-029's
  `made` also needs that record completed, naming the output's SHA-256 and made at the frozen code
  (`experiments/E-029-s3-read/run.py:228-234`). p5: a rerun committed by hand whose output was
  reformatted after its record was written, and one whose record says it failed, both pass the push
  ("check --push: 0 problem(s)"); `made` would refuse both, and neither output can ever be removed,
  so the suite could not reach its verdicts. Only a hand commit makes such a pair (a step writes
  both and commits them together, and `written` checks the SHA-256 first). Fix, in V1's check: read
  each adding commit's record and require `status == "completed"` and `output_sha256` equal to the
  SHA-256 of the output's blob (optionally V1's `freeze.code_problems` with V1's `READER_FILES`,
  which `lists` already reads).
- **m-2. A wrong refusal by V1's check recurs on every later push.** PR-008:94-97 says an honest push
  that V1's check refuses is made with `--no-verify` and logged. But V1's check reads the whole
  history (`output_problems`, the registration), so a wrong refusal caused by a commit in it refuses
  every later push too; from then on every push needs `--no-verify`, and the guard is off until L3.6.
  No such refusal was found (p2), so this is a matter of saying it: PR-008 should say so, and that
  the log then records each such push.
- **m-3. PR-008's status paragraph stops at draft 14.** PR-008:13-17 lists the revisions "with draft
  14 after an eleventh (`dev/l3-review-11/`)" and does not name drafts 15 and 16 or the twelfth and
  thirteenth reviews. This text is registered as it stands.

## The thirteenth review's items

| Item | Status | Evidence |
|---|---|---|
| S-1 | **Closed for clones whose installed hooks are V1's and run.** `tools/check.py` holds the three hooks as V1 does at the commit hook and the push (`:161`, `:219`); the thirteenth review's hook edit is refused at both (test). A step refuses to commit with draft 15's hooks installed, naming pre-push, and commits once the hooks are installed at main (p1). Residuals: a non-executable hook passes the check (S-1 here); the floor does not reach the checkout that pushes everything that is not a step, whose hooks a branch can replace (S-2 here). | tests; p1 |
| S-2 | **Closed.** A removed lock or output, a removed and restored output, an output committed without its record and a reveal split over commits are refused at the push (tests; p4 c under four local settings). Every honest sequence p2 built passes, and the freeze then reads every output as made. Residual: the pairing is by path (m-1 here). | tests; p2; p4; p5 |
| S-3 | **Closed.** A record holds a count's value and only the name of any other variable: under `TORCH_HOME` in the home folder, an address-like value, a word and an empty value, the record has no local path, address or em dash by tools/check.py's own patterns; the steps' CONFIGs, `packages()` and `code_version()` hold none either (p3). | p3 |
| m-1 | **Closed.** PR-008:92-93, `tools/pre-push:37-39`, `tools/check.py:34-35`. | reading |
| m-2 | **Closed.** Importing E-028's or E-029's script sets no variable at all before a Run starts (p3 a), and the environment is read before `pin_threads` in `Run` (`haruspex/provenance.py:86`) and in the bundle (`experiments/E-028-s3-plant/run.py:333`). | p3; reading |
| m-3 | **Closed.** PR-008:109-111. The conclusion and a later push that edits `tools/pre-push` and `tools/check.py` pass (p2). | p2; reading |
| m-4 | **Closed.** PR-008:93-97. Residual: the refusal recurs (m-2 here). | reading |
| m-5 | **Closed.** `experiments/E-029-s3-read/run.py:32`; PR-008:414-416 names `GLIBC_TUNABLES`. | reading |
| m-6 | **Closed.** A replace ref that hides a slip in a frozen file, and one that replaces V1's `tools/check.py` with a check that passes everything, are both ignored: the push is refused although plain `git show` reads the replacement (p4 a). `git show REV:PATH` applies no textconv unless asked (p4 b). | p4 |
| m-7 | **Closed.** `tools/register.py:15-20`. | reading |

## Each actor, and what they could choose after seeing

- **The planter:** unchanged. Its run records, revealed as `runs.json`, now hold variable names
  rather than values, and nothing a step imports sets one (p3). It draws everything before the
  commitment and never runs the reader.
- **The reader:** unchanged; locks once.
- **The orchestrator:** sees the reruns before the reveal and can stop the suite, which counts as
  not met. Draft 16 adds no choice: a removed or doubled output is refused, and a hook refusal at a
  step's commit leaves the files written, committed when the step runs again (p2).
- **Anyone who can push to main:** from a clone whose V1 pre-push is installed and executable,
  every slip tried is refused. From a clone whose pre-push is not executable (S-1) or is a branch's
  (S-2), nothing judges the push. `--no-verify` remains, as PR-008 states.
- **Anyone who can write files in a clone:** as before (hooks and the interpreter's start-up run
  code); can also change a hook's mode (S-1).

## What was checked and found sound

- The six test files (`tests/test_harness_freeze.py`, `tests/test_e028_planter.py`,
  `tests/test_e029_suite.py`, `tests/test_harness_s3.py`, `tests/test_tools_check.py`,
  `tests/test_provenance.py`) pass at 4c9e5bf: 137 tests in 11.7 minutes through the pool
  (`tests.txt`).
- `hooks_problems` accepts every honest clone tried and refuses the ones it should (p1): the
  registering clone; a fresh clone with the hooks installed at main; a linked worktree (its
  `--git-path hooks` is the shared folder); `core.hooksPath` absolute or relative; the install script
  run from a subdirectory, with the default folder or a relative `core.hooksPath` (git's
  `--git-path` answers relative to the subdirectory and the script installs where git looks); hooks
  linked to the working tree's files. It refuses a clone with no hooks and one with draft 15's hooks,
  naming the hook and the fix. A clone with `core.autocrlf=true` is refused too, which is right: its
  install script and hooks cannot run with CRLF line ends. In every accepted clone with a real
  folder, a slip in the freeze was refused at the push.
- The registering push with V1 not pushed first, and every honest push of p2, pass the hook; the
  registering clone, the planter's fresh clone right after the registration and the reader's clone
  at the commitment commit commit their steps.
- `held`'s removal rule refuses only removals: merges of branches begun before any output (main
  merging the branch, and the branch merging main then main fast-forwarding), an octopus merge that
  brings two reruns and a docs branch, and a criss-cross merge with two merge bases all pass (p2).
- `record_of` in `tools/check.py` (`:165-171`) and in E-029 (`experiments/E-029-s3-read/run.py:209-214`)
  pair the same paths; the steps and the guard agree on every output p2 made, and on which merge
  resolution of a record conflict may be kept (either side, p2 "ours" and "theirs").
- The reveal rule: two clones revealing the same nine files and merging pass, as E-029's own rule
  (`record_checks`) reads them (p2).
- A rerun or score made twice, as PR-008 allows, and later merges never break the ordering checks
  E-029 makes: a second commit of one content after the reveal still has its first before it, which
  is what `after_one` needs (reading).
- The history-wide read refuses nothing at the registration: no commit in any ref of this
  repository has ever held a path under `ONCE` or `MADE`, or under `blind/s3` (187 commits read).
- Performance: at the end of a full-size record (274 commits, 40 reruns, the reveal, 40 scores, the
  verdicts) one push through the hook takes 26 seconds (27 CPU-seconds, three checks), and the
  freeze's reads that `made` makes for 80 outputs take 6.6 seconds (p2 `full_size`).
- Local settings that change git's printed output (`color.ui=always`, `log.showRoot=false`,
  `core.quotePath=false`, `log.diffMerges=first-parent`) change no verdict: an honest push passes
  and a removed lock is refused under each (p4 c).
- No step's committed output copies an environment or path value: the run record's fields, the
  commitment's compute and the lock's code record hold counts, names, relative paths and versions
  (p3, reading `haruspex/provenance.py`, E-028's `bundle` and E-029's `lock`). The change touches no
  earlier experiment: nothing reads `numeric_variables`, and Level 2's reader check lets
  `haruspex/provenance.py` differ (`experiments/E-013-s2-read/run.py:49`).
- The hook's interpreter (`python3` from `PATH`, 3.12 here) parses V1's `harness/freeze.py` and
  `harness/level3_score.py`; a Python without `tomllib` would make V1's check crash, which refuses
  the push rather than passing it.
- This repository's shared hooks folder holds 4c9e5bf's `tools/pre-commit` and `tools/pre-push`,
  byte for byte, and no `core.hooksPath` is set (read only).

## Probes

Each probe's script, output and `/usr/bin/time` file are in this folder (`common.py` holds what they
share). The pool ran everything. p1 ran three times: the first run's last scenario cloned an origin
that the scenario before it had left with a slip, so the probe now resets origin first, and the
third run added the CRLF clone; the table times the final run, and the total counts all three. p5
ran twice: in the first, the later cases were refused as non-fast-forward because origin was not
reset between cases. About 5 CPU-seconds of untimed checks (the history's Level 3 paths, the shared
hooks folder, mount options) are counted as an estimate.

| Probe | What it does | CPU, user + system (s) |
|---|---|---|
| tests | the six Level 3 test files (`tests.txt`) | 986.5 |
| p1_hooks | `hooks_problems` and `freeze.commit` in 12 clone setups; the shared hooks folder | 53.5 |
| p1_hooks, earlier runs | the same, before the origin reset and the CRLF clone | 98.7 |
| p2_guard | a whole honest record through the real hooks, the freeze's view of it, the conclusion; the full-size push | 168.5 |
| p3_env | variables set by the steps' imports; a Run under varied variables; CONFIGs, packages | 12.2 |
| p4_git | replace refs, textconv, four local git settings | 44.1 |
| p5_pairing | output and record pairs that `made` refuses, pushed | 26.9 |
| p5_pairing, first run | the same, before the origin reset | 24.6 |
| untimed checks | estimate | 5 |
| **Total** | | **1,420.0 (0.39 CPU-hours)** |
