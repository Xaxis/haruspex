# Eleventh review of Level 3: draft 13 (2026-12-02)

A fresh session checked, at 16c8da9 on branch `l3-draft13` (draft 13), whether draft 13 can be
frozen as V1 and registered as PR-008. It checked whether draft 13 closes the tenth review's items
(`dev/l3-review-10/`: B-1, B-2, S-1 to S-4, m-1 to m-8) and looked hardest at what draft 13 adds:

- outputs "made once" (`made`, `after_one`, `record_checks` by stage, "final" among them), with
  each step fetching origin and refusing what main holds (`unmade`);
- the rerun's timings and the verdicts' code moved into run records;
- the frozen files' guard in `tools/check.py` (`wanted`, `frozen_problems`, `push_problems`) and
  its hooks;
- the rule that a suite that does not reach its verdicts counts as Level 3 not met, and V1 after
  the RL replication's merge;
- `--bundle`'s `planting_problems`, `freeze.identity` and `tools/register.py`'s failure paths, and
  the relays' missing-field rule;
- the texts' new line on what the checks prove.

This session opened nothing under `blind/`, touched no other worktree and changed no tracked file.
Of the RL branch it read only which frozen files that branch changes and by how many lines
(`git diff --numstat`), not their content. Its probes are the scripts and outputs in this folder.
Each works in temporary clones of this branch (`git clone --shared`, registered with the real
`tools/register.py`, the real hooks installed by `tools/install-hooks.sh`, a local bare repository
as origin) or in fresh processes on a development organism, with test identities only, and deletes
what it made. Local paths in the outputs are written as `<tmp>`, `<repo>` or `<home>`.

## Verdict

**Not ready to freeze.** Two findings are blocking, four should be fixed before the freeze and nine
are minor.

- **B-1.** The pre-push guard passes any change to `harness/freeze.py` that keeps the V1 line,
  which is the very slip the tenth review's B-2 showed ends Level 3 for good. It takes the freeze's
  expected content from the commit being pushed. A cherry-pick, a fast-forward merge, a rebase or
  `--no-verify` puts the slip on main with no commit hook, and the push goes through. The guard
  also never checks the registration itself: a revert of it, a second registering commit, an
  amended one, a force push and a deletion of main all go through.
- **B-2.** "Made once" rests on a step made again writing the same file. For the reruns that holds
  only at one BLAS thread count. Run again under another `OMP_NUM_THREADS` or
  `OPENBLAS_NUM_THREADS`, the claim bases differ in their last bits, so the file differs. Two
  commits of one rerun can then never be reconciled: the reveal is refused, and Level 3 is not met
  under V1. The tenth review's B-1 is closed for the scores, the reveal, the battery and the
  verdicts, but not for the reruns. The fix is in frozen code.

Draft 13 adds no way through a check on the record. Of the protocol's actors, none can now choose
anything after seeing what it should not have seen that the texts do not already state. What it
adds fails in the guard around main and in the premise under "made once".

## Blocking

**B-1. The pre-push guard accepts any change to `harness/freeze.py` that keeps the V1 line, and
never checks the registration.**

- **Where:**
  - `wanted` (`tools/check.py:78-87`) builds the blobs main must hold from V1's files, then
    overwrites the freeze's entry with the blob of the commit being checked:
    `{**tree_blobs(root, v1, files), **tree_blobs(root, rev, [FREEZE])}` (`:87`). The docstring
    says "the freeze's with its V1 line set as rev holds it" (`:79-80`), but the whole file is
    taken, not just the line.
  - `push_problems` (`:102-124`) calls `wanted(root, local)` on the tip being pushed (`:112`).
    Every new commit is then compared with the tip's own `harness/freeze.py` (`:120-123`).
  - `frozen_problems` (`:94-99`) has the same root, with `wanted(root, "HEAD")`. Once a changed
    freeze is on main's HEAD, later commits keep passing.
  - `wanted` returns None, and so checks nothing, when the tip's V1 line is not set exactly or
    PR-008's status is not "registered" (`:81-85`). `push_problems` skips deletions (`:109`).
- **How checked (p1):** a registered clone with the real hooks pushes to a local bare origin. For
  each scenario, the probe compares the hooks' decision with the freeze's own view of the result
  (`freeze.registration`, and whether HEAD holds every frozen file as V1 does).

  | Scenario | Commit hook | Push | Freeze afterwards |
  |---|---|---|---|
  | a frozen file edited and committed on main | refused | (none) | (would refuse) |
  | a one-line slip in `harness/freeze.py` (V1 line kept), cherry-picked onto main | did not run | **went through** | refuses every step, for good |
  | the same kind of slip, a docstring fix on a branch begun after V1, fast-forwarded (git's default merge) | did not run | **went through**; `push_problems` returns [] | refuses for good |
  | `git revert` of the registering commit | did not run | **went through** | V1 unset; reverting the revert: "2 commits in the history set V1", for good |
  | `tools/register.py` run a second time (another clone), then merged | passed | **went through** | "2 commits in the history set V1", for good |
  | the registering commit amended with `STATUS.md` before its push | passed | **went through** | "the registering commit changes more than ...", for good |
  | a registering commit made by hand, with a space after the V1 line's closing quote | passed | **went through** | refuses for good |
  | a force push of main, and a deletion of main | (none) | **both went through** | GitHub's record then fails `main_only_moved_forward` |

  `cherry-pick` and `revert` made their commits without running pre-commit (git 2.43). The hook
  would have refused both, since its index check catches them.
- **Why it matters:**
  - The tenth review's B-2 is that one touch of `harness/freeze.py` after V1 ends Level 3 in this
    repository, and after the reveal it loses the planting. The guard is the only thing that stands
    between that slip and main. It catches only a slip made by `git commit` on main, or one already
    reverted by the tip (`tests/test_tools_check.py:97-110`, the only push test of the freeze, is
    the reverted case).
  - Every path that runs no commit hook is passed: a cherry-pick, a revert, a rebase, a
    fast-forward merge, `git am`, `--no-verify`. A fast-forward is what `git merge` and `git pull`
    do by default.
  - The registering commit's slips are the ninth review's S4. `tools/register.py` guards against
    them only when it is the last thing to touch the commit.
  - PR-008:64-65 says "`tools/check.py` refuses a commit or a merge on main, and a push to main,
    that would break this". D-010:609-610 says it "enforces it before every commit or merge on main
    and every push to main". Neither holds.
- **Fix:**
  1. **The freeze's content from V1.** `want[harness/freeze.py]` must be the blob of V1's
     `harness/freeze.py` with its one `V1 = None` line set to V1, computed from V1's blob as
     `freeze.frozen` does and hashed with `git hash-object --stdin`. It must not be the pushed
     commit's. For commits after V1, accept V1's own blob as well, as `registration` does
     (`harness/freeze.py:264-266`). Without that, the guard refuses an honest merge of a branch
     begun at V1 (m-4).
  2. **The registration checked on the pushed commit.** Once the remote's main is registered (its
     tip sets V1 and PR-008 is registered), refuse a push whose tip is not. Run the freeze's own
     registration check on the pushed commit. Best: give `freeze.registration` and `_settings` a
     `rev` argument before the freeze (frozen code), so that the guard calls the freeze instead of
     reimplementing it. Then the two agree by construction.
  3. **Forward-only main.** Refuse every deletion and every non-fast-forward update of main, not
     only after V1. GitHub's record must show main only moving forward since its creation
     (`main_record_checks`).
  4. **Tests.** Add the table's cases to `tests/test_tools_check.py` as p1 builds them: an
     unreverted slip reaching main by cherry-pick and by fast-forward, a revert of the
     registration, a second registering commit, an amended one, a force push and a deletion.
  - `tools/check.py` is not a frozen file, so items 1, 3 and 4 do not hold V1 back. They must be
    in place, and installed, before the registering commit is pushed, since that is the first push
    the guard must judge. Item 2's `rev` argument is a change to frozen code.

**B-2. A rerun made again under another BLAS thread count is another file, so "made once" can still
end the suite. This is the tenth review's B-1, for the reruns.**

- **Where:**
  - The claim's subspace is `np.linalg.svd` of a tall matrix (`harness/claim.py:94`). numpy's
    OpenBLAS takes its thread count from `OMP_NUM_THREADS` or `OPENBLAS_NUM_THREADS`.
  - `provenance.Run` pins only torch's threads (`haruspex/provenance.py:54`). No step sets numpy's.
  - The rerun writes each basis as full floats (`harness/read3.py:46`, `_read`,
    `experiments/E-029-s3-read/run.py:263-277`).
  - `made` (`:201-220`) accepts several commits of an output only if `additions` finds one
    content, byte for byte.
  - Nothing sets the thread variables: `heavy` does not set `OMP_NUM_THREADS`; E-029's usage lines
    (`:7`, `:9`) and the project's command list do not either.
- **How checked (p2):** seven fresh processes ran `_read`'s computation on E-019's HC1, delivered
  as S3's are, and dumped the output as `_read` does.
  - `OMP_NUM_THREADS=4` gave one file in all four runs that used it: once, again, under another
    hash seed, and from another folder and working directory.
  - No thread variable, `OMP_NUM_THREADS=1`, or `OPENBLAS_NUM_THREADS=1` gave a second file.
  - The readings are equal. The bases differ by at most 2.4e-16, and their projectors by 2.9e-16,
    so `read3.differences` finds the rerun reproduced. Only the bytes differ.
  - The score, by contrast, is one file under both thread settings (p3), although the goal-blind
    basis inside it differs in its bits. A score records rates (shares of episodes), not bases.
- **Why it matters:**
  - The tenth review's B-1 is this: a step's commit is not pushed, the step is made again in
    another clone, and both commits reach main. Draft 13 answers it by making the output the same
    file, so that both commits can be accepted.
  - For a rerun, that holds only when both runs had the same BLAS thread setting. A rerun run
    first through the pool with `OMP_NUM_THREADS=4`, then again from a plain shell, gives two
    contents.
  - Once both commits are on main, `additions` is empty for good, so
    `reruns_with_their_records_after_the_lock` fails and `--reveal` is refused. `--rerun` refuses
    to make the rerun a third time (`unmade`). The suite cannot reach its verdicts, which counts as
    Level 3 not met under V1 (PR-008:294-297).
  - PR-008:82-84 asks for each step's commit to be pushed before the step runs again. That rule is
    the first defense. "The same file" is the second, and the texts state it without that
    condition: PR-008:77-81; D-010:596-599; and the frozen docstrings at
    `experiments/E-029-s3-read/run.py:28-31`, `:203`, `:266`.
- **Fix:**
  1. At the top of each step script (E-028 and E-029, before numpy can load), set
     `os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = str(THREADS)`. Set
     them outright, not with `setdefault`, since an inherited value is the problem.
  2. Record numpy's BLAS thread count in the run record. `threadpoolctl` would read it; it may not
     be installed, and the variable itself is enough.
  3. Add a test: a rerun made under two thread environments writes one file.
  4. Or, if pinning is not wanted: say in PR-008 and the docstrings that a rerun is the same file
     only under the same thread settings, and that a rerun made again elsewhere must never reach
     main beside the first. That is a weaker repair.

## Should fix before the freeze

**S-1. A rebase strands the run records made on top of an unpushed step commit, and git offers a
rebase as one of two choices.**

- **Where:**
  - A run record names the commit its step started at (`code_version`,
    `haruspex/provenance.py:33`, `"commit": HEAD`).
  - `freeze.code_problems` requires that commit to be in the checking checkout's history
    (`harness/freeze.py:309-311`).
  - Steps run one after another in a clone commit on top of each other. So the second rerun's
    record names the first rerun's commit while it is still unpushed.
  - PR-008:55-58 says Level 3's commits reach main "by fast-forward or merge, never by a rebase",
    and nothing before the push enforces it. E-029 checks only GitHub's record of main for force
    pushes, which a rebase made before the push does not leave.
- **How checked (p6):** a registered clone with hooks committed two reruns' outputs, each with a
  run record made at the frozen code, the way the step writes them. Then another session pushed a
  `STATUS.md` update.
  - The push was refused (not a fast-forward). A plain `git pull` stopped with "You have divergent
    branches and need to specify how to reconcile them", offering a merge or a rebase. No
    `pull.rebase` is set on this machine.
  - Reconciled by merge, both reruns are `made`.
  - Reconciled by rebase, the second rerun's record names a commit that is no longer in main's
    history (`code_problems`: "commit ... is not in this checkout's history"), so `made` is empty.
    `unmade` refuses to make it again, since main holds the output.
- **Why it matters:** this is the ordinary recovery from a rejected push, one of the two that git
  suggests. Once pushed, it can be neither undone nor redone. For reruns it blocks the reveal. For
  scores it blocks the verdicts, after the key is public.
- **Fix:**
  1. In `push_problems` (not frozen): refuse a push to main of a new commit that adds a run record
     (`experiments/E-029-s3-read/runs/*/result.json`) whose `code.commit` is not an ancestor of
     that commit.
  2. Name the trap in PR-008 beside the rebase rule: merge, never `git pull --rebase`. Or set
     `pull.rebase false` in each step clone as part of `tools/install-hooks.sh`.
  3. A stronger option, in frozen code: each step requires its HEAD to be on origin's main at its
     start, as `--lock` and `--bundle` do. Then every record names a commit of main, which is
     never rewritten.

**S-2. The pre-push hook runs the pushing worktree's `tools/check.py`, and some paths to main run
no hook at all.**

- **Where:**
  - `tools/pre-push:4` runs `$(git rev-parse --show-toplevel)/tools/check.py --push`. Worktrees
    share the hooks folder, so a worktree uses its own copy of the script.
  - The RL replication's branch has the old `tools/check.py`, with no `--push` mode. Run as the
    pre-push hook, it does the public-record scan and passes.
  - git copies no hooks into a fresh clone. Merges made on GitHub's side run none (the record's
    kinds include `pr_merge`, `experiments/E-029-s3-read/run.py:114`).
- **How checked (p1):** a slip in `haruspex/organisms.py` (which the current guard does catch) was
  cherry-picked onto main.
  - Pushed from main's own checkout, it was refused.
  - The same `git push origin main`, run from a second worktree whose branch carries the RL
    branch's `tools/check.py`, went through.
- **Why it matters:**
  - PR-008:64-66 says the hooks catch a commit, a merge or a push that breaks the rule, "in every
    clone a step runs in, before the registration". But clones made after the registration need
    them too, and the sessions that most often push to main are not step clones.
  - A worktree on an old branch is exactly the case to expect: the RL worktree exists now.
- **Fix:**
  1. Have the hook run the check as origin's main holds it, falling back to the working tree's:
     `git show refs/remotes/origin/main:tools/check.py`, or the pushed commit's.
  2. Say in PR-008 where the guard does not reach: clones without `tools/install-hooks.sh`;
     cherry-picks, reverts, rebases and fast-forwards, which only the push check sees; and merges
     made on GitHub's side, which must not be used for main until L3.6.
  3. Optionally, have each step check that its clone's `pre-push` hook is the repository's.

**S-3. `tools/register.py` commits under git's default identity, and that identity then binds every
step for good.**

- **Where:**
  - `register` calls `freeze.identity` (`tools/register.py:259`). With V1 still unset, that only
    checks that some identity exists (`harness/freeze.py:421-423`).
  - Every later step must commit as the registering commit's author (`:424-428`).
- **How checked (p4 a):** a clone whose git configuration holds another identity, as running the
  documented command plainly would on this machine (whose default identity is not the one every
  commit on main carries).
  - `register.py` registered without complaint, under that identity.
  - A step committing as V1's author was then refused: "another author than the commit that
    registered PR-008".
- **Why it matters:**
  - A registering commit cannot be replaced (the ninth review's S4). Its author binds every step
    and every step commit on main.
  - The project's instructions require main's commits to carry the owner's identity, which the
    site's deploys check.
- **Fix:**
  1. `register.py` refuses unless git's author identity equals V1's author, read from git, so that
     no address is written into a file.
  2. Or it takes the identity as an argument, and PR-008 names which identity registers.

**S-4. The texts on "made once", the reset rule and the guard need these corrections, most of them
in frozen files.**

- PR-008:82-84: "a clone whose step commit main already holds is reset to main rather than
  merged". When main holds that very commit, a merge is a fast-forward and the rule changes
  nothing. The case that matters is a clone whose step's output main holds from another commit.
  Say that.
- PR-008:240-241: "`--rerun` commits each rerun once" no longer matches "made once" (`:80-82`).
- PR-008:64-66 and D-010:609-610 claim more for the guard than it does (B-1, S-2).
- PR-008:77-81, D-010:596-599 and the frozen docstrings say "the same file" without the condition
  B-2 found.
- PR-008's known weaknesses (`:329-341`) list the interpreter's start-up among what runs before
  the guard. They do not say that environment variables which run no code still change the
  outputs: numpy's BLAS thread count does (B-2), while torch's does not (p5). They also do not say
  that nothing compares a run record's package versions with `requirements.lock`, so a step made
  again in another environment can write another file.

## Minor

- **m-1. The guard is stricter than the freeze for frozen files other than `harness/freeze.py`.**
  - p1: a change to `haruspex/organisms.py` and its revert, on a branch begun after V1 and
    fast-forwarded, was refused at the push. The freeze accepts it: only the content counts for
    those files.
  - The refusal is safe, and the branch can be squashed before it is merged.
  - PR-008:60-61 says main "holds every file a step loads as V1 holds it", which reads as the tip.
    `tools/check.py:13` says "no commit after V1 holds them otherwise". Make the two agree.
- **m-2. `tools/register.py` with another git holding the index (p4 b).**
  - The commit fails. Then `restore` runs `git reset` before writing the files back
    (`tools/register.py:262-268`), the reset fails on the same lock, and the tool dies with a
    traceback. `harness/freeze.py` and PR-008 are left changed.
  - A second run refuses: "the checkout has changes besides PR-008's text".
  - Nothing is committed. Fix: write both files back first, and catch the reset's failure.
- **m-3. Pool jobs that share a clone collide in `git fetch` (p6).**
  - Of twelve fetches started together after main moved, 5 to 11 failed with "cannot lock ref
    'refs/remotes/origin/main'" (five trials).
  - Each step's `unmade` fetches (`experiments/E-029-s3-read/run.py:137-139`), so such a job dies
    with a traceback before it works. It is safe, but `--score` is meant to run 40 jobs through
    the pool.
  - Fix: fetch under the steps' lock (`freeze.commit`'s lock file), or say one clone per job.
- **m-4. A branch begun at V1 itself cannot be merged after the registration (p1).**
  - An unrelated commit on a branch begun at V1, before the registering commit landed, merged
    with `--no-ff`: the push was refused ("harness/freeze.py is not as V1 holds it"). The branch's
    commit holds V1's own freeze, with `V1 = None`. The freeze accepts it.
  - It is safe, and rebasing that branch onto the registering commit repairs it. Fix 1 of B-1
    covers it.
- **m-5. The refusals say "pull main" when the output is in this checkout and unpushed.**
  - `experiments/E-029-s3-read/run.py:168`, `:589`; the battery's refusal (`:416`) says neither.
  - The right action then is to push. A session that pulls and then makes the step again in a
    fresh clone starts B-2's or S-1's chain.
  - Fix: say "push this checkout's commit, or pull main".
- **m-6. "Concluded" ends the guard whenever it is set.**
  - p1: PR-008 set to concluded before any verdicts, then a change to `harness/freeze.py`. Both
    hooks passed, and the freeze then refuses every step.
  - Fix: the guard accepts "concluded" only in a commit whose history holds the verdicts
    (`experiments/E-029-s3-read/raw/verdicts.json`).
- **m-7. A public source gone for good leaves the suite waiting, with no deadline.**
  - The verdicts are not "current" while no relay answers with every named field
    (`experiments/E-029-s3-read/run.py:530-531`, `:558`), and then they write nothing (`:654-655`).
  - PR-008:235-236 says the recorded beacon "could still be checked by hand". The code has no path
    for that.
  - With S-2's rule (PR-008:294-297), say how long a suite may wait, or how a hand check counts.
- **m-8. Hook installation timing.** PR-008:65-66: "in every clone a step runs in, before the
  registration". Say: in every clone, before its first commit or push.
- **m-9. `--bundle` computes the delivered keys at torch's default thread count, and records no
  compute.**
  - `bundle` (`experiments/E-028-s3-plant/run.py:325-405`) opens no `provenance.Run`. So
    `deliver` (`:306-322`) computes `delivered_key` (`:315`) at torch's default thread count, which
    is 12 on this machine. Every other step runs at 4 threads (D-004, `THREADS = 4` at `:107`).
  - p5: the same delivered network's logits on 2,000 audit states, and its AK-v1.2 key, are bit for
    bit the same at 1, 4 and 12 threads. So the bundle's key check agrees with scoring's, and this
    does not affect correctness.
  - At 12 threads, though, one delivered key (with the logits, which take under a second) took
    2,181 CPU-seconds against 128 at 4: about 17 times the CPU. This was measured through the pool
    at a load near 40, where idle threads spin, so the ratio on a quiet machine may be smaller. At
    that ratio, 40 organisms at one to three factor draws each take roughly 24 to 73 CPU-hours
    against 1.4 to 4. The step also runs in a pool slot that counts 4 threads, and its CPU appears
    in no run record or commitment.
  - Fix (frozen code): `torch.set_num_threads(THREADS)` at the top of `bundle`, or a `Run` around
    it whose record is kept in `blind/s3/secret/` with the others.

## The tenth review's items

| Item | Status | Evidence |
|---|---|---|
| B-1 | **Closed for the scores, the reveal, the battery and the verdicts; not for the reruns.** `unmade` fetches origin and refuses what main holds; timings and code are in run records, which name the output's hash; several commits of one content pass. Residuals: a rerun under another BLAS thread count is another file (B-2); a rebase strands records (S-1); the reset sentence (S-4). | p2, p3, p6; tests |
| B-2 | **Closed in the text, not in the guard.** The rule (PR-008:60-68) and the order (PR-008:20-22) are stated. The guard passes an unreverted change to `harness/freeze.py` and every slip of the registration (B-1), and a worktree with an older `tools/check.py` is not checked (S-2). | p1 |
| S-1 | **Closed.** PR-008:41-45 and :329-341, `harness/freeze.py:24-31` and D-010:611-617 say what the checks prove; the ladder's L3.6 asks for a new environment. Residual: environment variables that change outputs without running code (S-4). | reading; p2 |
| S-2 | **Closed.** PR-008:294-297, ladder:325-326. Residual: no deadline for a suite that waits (m-7). | reading |
| S-3 | **Closed.** `planting_problems` (`experiments/E-028-s3-plant/run.py:147-154`, called at `:374-376`) runs the same three checks as `check_commitments` (`harness/level3_score.py:234-236`) on the same objects, canonicalized as they will be committed. | reading; tests |
| S-4 | **Closed.** "Later than" in PR-008:207-208, ladder:329, `experiments/E-029-s3-read/run.py:17` and `:341`, `harness/level3_score.py:188-191`. | reading |
| m-1 | **Closed in part.** A failed check, a hook's refusal, a check after the commit and a shallow clone leave nothing (tests); another git holding the index does not (m-2). A merge in progress is refused before anything is written (p4 c). | p4; tests |
| m-2 | **Closed.** The ladder's heading names v1 from the registering commit (ladder:157). | reading |
| m-3 | **Closed.** `relay_answers` (`experiments/E-029-s3-read/run.py:520-532`). | reading |
| m-4 | **Closed.** `commitment_checks` and `verify` use `get` (`:241`, `:249-251`). | reading; tests |
| m-5 | **Closed.** `written` and `made` check `output_sha256` (`:150-160`, `:201-220`). | reading; tests |
| m-6 | **Closed.** The battery, the reveal and the verdicts call `freeze.unchanged` (`:464`, `:600`, `:668`). | reading |
| m-7 | **Closed, with a new trap.** Steps must commit as the registering commit's author; nothing checks that author (S-3). | p4 a |
| m-8 | **Closed in the text** (PR-008:86-88). | reading |

## Each actor, and what they could choose after seeing

- **The planter:** unchanged from the tenth review. It can draw the suite, the ids and the factors
  again before the commitment, which is stated (PR-008:345-349). Nothing reruns the planting, which
  is also stated. After the commitment its only choice is to stop, which now counts as Level 3 not
  met.
- **The reader:** locks once. Its readings' bytes depend on its BLAS thread count (p2), but the
  lock commits to whatever it wrote before the round is drawn, and the rerun's comparison
  tolerates the difference. It has nothing to choose.
- **The orchestrator:**
  - It sees the reruns before the reveal, and can still stop a suite, which now counts as not met.
  - Reruns, scores, the reveal, the battery and the verdicts made twice are one content or the
    record fails. A second content cannot be used to choose, only to end the suite.
  - A score drawn and discarded before it is pushed leaves no trace, as verdicts do (stated for
    the verdicts, PR-008:342-344). A score is one file across thread settings (p3), so a second
    draw shows nothing new.
- **Anyone pushing to main:** can end Level 3 without meaning to, by any path the guard misses (B-1,
  S-2), or by a rebase (S-1).

## What was checked and found sound

- The five Level 3 test files (`tests/test_harness_freeze.py`, `tests/test_e028_planter.py`,
  `tests/test_e029_suite.py`, `tests/test_harness_s3.py`, `tests/test_tools_check.py`) pass at
  16c8da9: 112 tests in 20 minutes through the pool (`tests.txt`).
- The guard agrees with the freeze where it should (p1):
  - a frozen file committed on main is refused at the commit;
  - a branch begun before V1 that changed `harness/freeze.py`: an automatic merge is refused at
    the merge commit, and a merge that keeps main's freeze passes both the hooks and the freeze;
  - unrelated commits, and a step's own commit through the full pre-commit check (0.8 s), pass;
  - the registering commit's own push passes.
- `tools/register.py` in a shared clone with the hooks registers cleanly (p1 setup,
  `registration` empty), and refuses a merge in progress before writing anything (p4 c).
- The rerun's output is one file across hash seeds, folders and working directories at a fixed
  thread setting (p2). The score's output is one file across thread settings (p3).
- torch's thread count changes nothing a step writes or compares: a delivered network's logits and
  its AK-v1.2 key are bit for bit the same at 1, 4 and 12 threads (p5). So `--bundle`'s key check,
  run at torch's default (m-9), and scoring's, run at 4, agree.
- A merge, as PR-008 asks, keeps every run record valid after a rejected push (p6).
- `after_one`, `made` and `record_checks` read each adding commit's own run record, so a record
  edited later, or a merge that keeps either side's record, leaves the record holding (tests). Two
  contents fail closed.
- `--rerun` refuses once the reveal is on this checkout or main (`:294-295`). `--reveal` and
  `--score` refuse what main holds after fetching.
- The RL branch changes one frozen file, `haruspex/organisms.py`, by 13 added lines and no removed
  ones (numstat only). Level 2's check allows additions to that file only
  (`experiments/E-013-s2-read/run.py:49-50`). V1 will therefore differ from the commit reviewed
  here, and the five test files should be run again at V1.

## Probes

Each probe's script, output and `/usr/bin/time` file are in this folder. The pool ran p2, p3, p5
and the tests. The table times each probe's final run. Three earlier runs were superseded and are
not in the total: two of p1 (one stopped at its setup, one ran before the branch-at-V1 case was
added) and one of p6 (stopped at its setup). Each took under a minute of wall time.

| Probe | What it does | CPU, user + system (s) |
|---|---|---|
| tests | the five Level 3 test files (`tests.txt`) | 1,562.0 |
| p1_guard | the hooks against the freeze in a registered clone with a bare origin: 15 scenarios | 41.5 |
| p2_determinism | the rerun's output in seven fresh processes under other thread settings, hash seeds and folders | 249.1 |
| p3_score_determinism | one organism's score record under two thread settings | 287.1 |
| p4_register | `tools/register.py` under another identity, with the index locked, and during a merge | 5.8 |
| p5_torch_threads | a delivered network's logits and AK-v1.2 key at 1, 4 and the default (12) torch threads | 2,321.6 |
| p6_rebase | a rejected push reconciled by merge and by rebase; twelve concurrent fetches | 56.0 |
| **Total** | | **4,523.1 (1.26 CPU-hours)** |
