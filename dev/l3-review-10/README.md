# Tenth review of Level 3: draft 12 (2026-12-02)

A fresh session checked, at eef071a on branch `l3-draft12` (draft 12), whether draft 12 can be
frozen as V1 and registered as PR-008. It checked whether draft 12 closes the ninth review's items
(`dev/l3-review-9/`: B1, S1 to S5, m1 to m10) and whether what it adds opens new holes. Draft 12
added these:

- modules judged by where they lie (`freeze.where`, `linked`, `placed`, `_library`, `refusal`);
- experiments loaded by path through `freeze.load`, and the file lists `PLANTER_FILES` and
  `READER_FILES`;
- cut histories refused (`cut`), and the battery "drawn once" (`held`, `additions`);
- serialized self-commits (`freeze.commit`, `identity`, `written`), including `--bundle` and
  `--lock`;
- `battery.json` as a function of public data, drawn only at origin's main;
- verdicts committed once, with gaps counted as staleness, and relays compared on named fields;
- `--verify`'s stray-file and commitment checks;
- `tools/register.py`, and the V1 line alone.

This session opened nothing under `blind/`, touched no other worktree and changed no tracked file.
Its eight probes are the scripts and outputs in this folder. Each works in temporary clones of this
branch (`git clone --shared`, registered with the real `tools/register.py` where the freeze
matters), or in small temporary repositories, or reads public APIs. The clones are deleted when the
probe ends. Local paths in the outputs are written as `<tmp>`, `<repo>` or `<home>`. It also ran
the four Level 3 test files: 97 passed (`tests.txt`).

## Verdict

**Not ready to freeze.** There are two blocking findings, four should-fix and eight minor. Both
blocking findings are honest-run failures. Neither involves an adversary. Each stops the suite for
good, possibly after the reveal. Both fixes are small:

- **B-1.** A step's output committed twice ends the suite. This is S3's sibling: S3 was fixed for
  the battery only.
- **B-2.** Main must hold every frozen file at V1's content until the verdicts, and nothing says so
  or enforces it. One touch of `harness/freeze.py`, even reverted, ends Level 3 in this repository.
  The RL branch now in flight changes a frozen file.

The ninth review's items are closed for the cases they named, with residuals noted below. The line
PR-008 draws (PR-008:289-296) is honest about an adversary inside a step's own process and about the
planting resting on trust. It is incomplete about what runs before the guard, and D-010:580-583
overstates it (S-1).

## Blocking

**B-1. A step's output committed twice ends the suite: a rerun before the reveal, the reveal and a
score after it. Two different verdicts pass unnoticed.**

- **Where:** `committed` (`experiments/E-029-s3-read/run.py:175-179`) requires one content added by
  one commit in the whole history (`freeze.once` through `additions`, `harness/freeze.py:152-170`).
  `record_checks` requires each rerun and each score, and the run record beside it, to be
  `committed` (`:439-443`, `:454`, `:465-467`). It also requires each revealed file to be
  `committed` (`:457-458`).
  - `--rerun` (`:239`), `--reveal` (`:534`), `--score` (`:563`) and `--verdicts` (`:591`) check only
    this checkout's history (`freeze.ever` on HEAD) before they work.
  - `--lock` fetches origin and checks origin's main too (`:260-261`), as `--bundle` does. Only the
    battery was made "drawn once" (`:353-357`, PR-008:195-198).
- **How checked (p2, the real steps on the suite test's world):**
  - **A.** A rerun was made again in a second checkout from before the first rerun's commit, then
    merged. Its output differs from the first: it holds timings (`harness/read3.py:51-59`).
    `committed` of both the output and its record is None. `record_checks("reveal")` fails
    `reruns_with_their_records_after_the_lock`, and the reveal is refused.
  - **B.** A score was made again from before the first score's commit, then merged. Its output
    equals the first; its run record does not (wall time). `additions(score)` is 2 and
    `committed(score)` is None. `--verdicts` is refused: "record checks failed:
    ['records_with_their_run_records_after_the_reveal']".
  - **C.** The verdicts drawn in a second checkout at another HEAD have another content, because
    they hold `code` and `loaded` (`:608-609`). Both are in history, and the record checks pass.
  - **D.** The battery drawn twice passes: two additions of one content. This is draft 12's fix.
  - The reveal was not probed separately. It fails by the same function, since `shown` must be one
    `committed` commit (`:457-458`).
- **Why it matters:**
  - The checks read the whole history and follow every parent of every merge. So once a second
    addition reaches main, no later commit can remove it, and the suite never reaches its verdicts.
  - For the reveal and the scores, this happens after the key is public: 150 to 220 CPU-hours of
    planting are lost (PR-008, Compute).
  - The trigger is ordinary. The reruns and the scores are one job per organism of S3, run through the pool
    (`:7-9`; scoring is about a CPU-hour each). Each step runs "in a full clone of its own"
    (PR-008:52). Pushing is a separate, manual act ("push it to main", `:550`).
  - Here is how it happens. A job whose commit was made but not pushed is lost track of, for example
    after a session ends. The step is run again in a fresh clone and pushed. The first clone is
    pushed later, and its push is refused as not a fast-forward. Pulling gives an add/add conflict
    on the run record. A merge, however it is resolved, keeps the first clone's commit in history.
    Only a rebase that drops that commit, or discarding the clone, avoids the stop. Nothing in
    PR-008 says which.
  - For the verdicts (C), two draws can disagree on `checks` or `agrees` if the public record was
    fetched at different times. Nothing names the one that counts. A contradiction is final only
    once it has been pushed.
- **Fix (any of these closes it; the first two together are best):**
  1. Fetch origin in `--rerun`, `--reveal`, `--score` and `--verdicts`, and refuse when origin's
     main already holds the output, as `--lock` does (`:260-261`). Say in PR-008 that each step's
     commit is pushed before the step is run again anywhere. Also say that a clone whose step commit
     cannot be pushed as a fast-forward is discarded, or rebased to drop that commit, and is never
     merged.
  2. Accept a step repeated with nothing changed that matters, as the battery is:
     - For the reveal and the scores, which are functions of committed data, accept several
       additions of one content (`additions`). Take the run record added in the same commit as the
       first addition on main's first-parent line.
     - For the reruns, move the timings out of the committed output into the run record, and treat
       the output the same way.
     - For the verdicts, move `code` and `loaded` into a run record, so that two draws on one
       record are one content, and have the second checker refuse two contents.
  3. Add these cases to `tests/test_e029_suite.py`, as p2 builds them.

**B-2. From V1 to the verdicts, main must hold every frozen file at V1's content. Nothing says so
and nothing stops a commit that breaks it. A touch of `harness/freeze.py`, even reverted at once,
ends Level 3 in this repository. The RL branch in flight changes a frozen file.**

- **Where:** `registration` (`harness/freeze.py:229-264`) refuses when any commit in the history
  holds a version of the file that sets V1, other than V1's content with that line set (`:246-247`).
  It also refuses when any commit after V1 holds the file otherwise (`:260-263`).
  - Every step refuses when a file it loads is not V1's (`problems`, `:274-293`).
  - The verdicts need the checkout to hold main (`experiments/E-029-s3-read/run.py:509`).
  - PR-008 and the ladder state no rule for main while S3 runs. `tools/check.py` (the pre-commit
    hook) does not look at the frozen files.
- **How checked:**
  - **p8, in a registered clone:**
    - **(a)** A one-line edit of `harness/freeze.py` (the V1 line kept) was committed and reverted
      by the next commit. The tree is exactly as registered. `freeze.problems` then gives "a commit
      in the history sets V1 otherwise than to V1 with V1's harness/freeze.py", and E-028 `--seed`
      refuses: "the frozen code has changed".
    - **(c)** The same edit and revert, made on a branch and merged with `--no-ff`, gives the same
      result.
    - **(b)** The same edit and revert for `haruspex/provenance.py` passes: for every other frozen
      file only the content counts.
  - **The RL branch:** a `git diff` of `rl-replication` against its merge base shows that its own
    commits append `s1_rl` to `haruspex/organisms.py` (13 lines). That file is in both
    `PLANTER_FILES` and `READER_FILES` (`harness/level3_score.py:168-171`). Level 3's drafts have
    not changed `organisms.py` since that base. Only code paths were compared; nothing of that
    branch's data was opened.
- **Why it matters:**
  - Level 3 runs for days on a main that other sessions share. A touch of `freeze.py` at any point
    before the verdicts can never be undone, because history on main is not rewritten. After the
    reveal it loses the planting. Before the planting it blocks any second registration
    (`:248-250`), so Level 3 under this code could not be registered again here.
  - A change to any other frozen file stops every step until it is reverted. Merging the RL branch
    after V1 would do exactly that.
  - PR-008:16-18 registers Level 3 "only once ... the RL replication, PR-006, replicated". So the
    natural order (RL merged, then V1) makes V1 a later commit than eef071a, holding `s1_rl`. The
    other order (V1 at eef071a, RL merged later) breaks every step. Neither order is stated.
  - This is S4's sibling at a later time: one slip ends Level 3.
- **Fix:**
  1. **Rule.** State in PR-008, and in the project's instructions, that from the registering commit
     to the verdicts:
     - main holds every file in `PLANTER_FILES` and `READER_FILES` at V1's content;
     - no commit touches `harness/freeze.py`, reverted or not.
  2. **Guard.** Add it to `tools/check.py`, run before each commit and each push (a pre-push hook
     catches merges, reverts and cherry-picks as well). When V1 is set, it runs
     `freeze.problems(root, V1, start=[])` on the commit and refuses on any problem. It is outside
     the frozen files, but it should be installed before the registration, in every clone a step
     runs in.
  3. **Order.** Merge `rl-replication`, or at least its change to `organisms.py`, before V1 is
     chosen, and register at that later commit. Otherwise hold that merge until the verdicts. Say
     which in PR-008.
  4. **Optional.** To make a reverted slip recoverable, the history rule could refuse only a
     registration or a step record made at a commit whose `freeze.py` differs. Any commit that
     differs is refused today. That is a design change and would need its own review.

## Should fix before the freeze

**S-1. PR-008's line leaves out the interpreter's start-up, and a file changed between the
guard's read and the loader's read.** These probes do not break the line PR-008 draws (an adversary
inside the step's process is excluded). They do break two of its claims: "the import guard ...
catch[es] ... files planted beside the code" (PR-008:289-290), and D-010:580-583's "the checks now
find a changed file however it is reached".

- **Where:**
  - `where` exempts the interpreter's library folders, "even where they sit inside the repository"
    (`harness/freeze.py:69-79`). The documented environment is `.venv` inside the checkout,
    ignored by git.
  - Python's `site` runs every `.pth` file in those folders, then `sitecustomize`, before the
    step's script. So does a `sitecustomize` on `PYTHONPATH`.
  - `refusal` hashes a file's bytes (`:333-342`), and then the loader reads the file again to
    compile it.
  - The text says only "the step's script and this file" run before the guard (`:24-26`,
    PR-008:290-291).
- **How checked:**
  - **p1, case 2:** `zz_planted.pth` and `zz_planted.py` in the clone's `.venv/.../site-packages/`
    patch the source loader so that `haruspex/organisms.py` runs one extra line. The planted line
    ran in E-028 `--seed`, in E-029 `--verify` and in a planter run record. Every check passed:
    the freeze check, `drift` [], `code_problems` [], `problems` [], the organisms hash V1's, dirty
    false, and git status clean.
  - **p1, case 5:** the same through `PYTHONPATH` and `sitecustomize`, with the same result.
  - **p7:** an inotify watcher in another process renames a changed `organisms.py` into place at
    the guard's open and renames V1's back after the loader's close. The planted line ran in all
    three steps, every check passed, and the file on disk is V1's afterwards.
- **Why it matters:**
  - For the reading, the second checker's rerun from a fresh clone answers this, provided its
    environment is fresh too.
  - For the planting nothing does (PR-008:294-296). The planter's checks therefore prove which
    tracked bytes were on disk, not what code ran.
  - An honest accident is also unseen: for example, an editable install, or a stray `.pth` in the
    checkout's `.venv` that changes a frozen module's behavior.
- **Fix:**
  1. **Texts.** Say that the interpreter's start-up (`.pth` files and `sitecustomize` in the
     library folders, which in the documented layout lie inside the checkout and are exempt, and
     the `PYTHON*` variables) runs before the guard. Say that a file changed between the guard's
     read and the loader's read, and changed back, is not seen. Drop "however it is reached" from
     D-010.
     - In PR-008:289-291, qualify "files planted beside the code".
     - In `harness/freeze.py:24-26`, name the same things.
     - Say that the second checker uses a new environment.
  2. **Optional, against accidents.**
     - Have the run record list every `.pth` and `*customize` file in the library folders with its
       hash, plus the `PYTHON*` variables set. `code_problems` compares them with a list fixed at
       V1 (the honest venv has `distutils-precedence.pth` and `_virtualenv.pth`).
     - Have the guard return a loader that compiles the bytes it hashed, which closes p7's window.

**S-2. No rule says what a suite that stops after the commitment counts as.**

- **Where:** PR-008 and the ladder say what fails Level 3 on a suite that reaches its verdicts
  (ladder:396-408, PR-008:200-206). The only restart rule is the planter's, before the commitment
  (PR-008:137-138). Nothing covers a suite that never reaches its verdicts.
- **Why it matters:**
  - The orchestrator sees each rerun's readings before the reveal. The delivered networks are public
    at the bundle, and AK-v1.2 is a computation on a network (with the member's key stream, which
    is secret; another stream estimates it). So the readings' accuracy can be estimated before the
    reveal; this was not run here.
  - Without a rule, stopping a suite that looks bad, and planting again, is a choice made after
    seeing.
  - B-1 and B-2 show that honest stops are possible too, and the record should say how they count.
- **Fix:** state in PR-008 and the ladder that from the commitment's commit on, S3 is V1's one
  suite. A suite that does not reach its verdicts, for any cause, counts as Level 3 not met under
  V1, with the cause logged, and no second S3 is planted under V1.

**S-3. The planter's secret records are first checked against the suite seed after the reveal.**
This is the ninth review's S1, for the other records.

- **Where:** `bundle()` (`experiments/E-028-s3-plant/run.py:315-390`) checks the run records'
  code (`:338`) and its own record (`:361`). It does not run `s3.check_mapping`,
  `s3.check_attempts` or `runs_hold`. These first run in `check_commitments`
  (`harness/level3_score.py:233-235`), which the reveal calls (`S.checked`,
  `experiments/E-029-s3-read/run.py:545`).
- **Why it matters:** a planter slip in the mapping, the attempts or the runs record would be found
  only after the key is public, which ends the suite there.
- **Fix:** run the three checks in `bundle()` before the commitment is written. The planter holds
  the seed and all three files at that point.

**S-4. The battery round: the code takes the first round strictly after the hour, while the rule the
lock commits to says "at least".**

- **Where:**
  - `battery_round` adds `BATTERY_LEAD` and calls `first_round_after`, which returns the first
    round whose time is strictly after (`harness/level3_score.py:174-176`, `:188-191`).
  - The texts say "at least": the battery rule committed in the lock
    (`experiments/E-029-s3-read/run.py:286`), PR-008:177-178, and the docstring at
    `harness/level3_score.py:189-190`.
  - The ladder says "an hour after" (ladder:321-322).
- **How checked (p5):** for each of the 30 push seconds in one period of the chain, the two rules
  disagree in 1. The push 2026-11-29T23:53:00Z gives round 6685633 by the code and 6685632 by the
  rule.
- **Why it matters:** in 1 case in 30 the battery is not the round the lock committed to. A second
  checker following the text (L3.6) would draw another seed and other situations, and the
  disagreement would surface after the reveal.
- **Fix:** make the texts say "the first round whose time is later than an hour after" (no code
  change). Or make the code take the round at that second when one falls on it.

## Minor

- **m-1. `tools/register.py`'s failure states.**
  - The commit at `tools/register.py:49` raises on a hook's refusal: p3 (c) shows an em dash in
    PR-008 giving a traceback. That leaves `harness/freeze.py` and PR-008 changed, and a second run
    refuses with "changes besides PR-008's text: ['harness/freeze.py']".
  - On a shallow clone (p3 e), the commit is made first, then `problems` finds the cut, then
    `reset --soft` (`:52`) leaves both files staged.
  - Nothing is committed in either case, but PR-008:26-28's "undoing it" overstates what happens.
  - Fix: check `cut` and run `tools/check.py` before writing. On any failure, restore both files
    from V1, and report a hook's refusal as a message, not a traceback.
- **m-2. The ladder cannot be set to v1 by the registering commit.** PR-008:16-17 says Level 3 is
  "registered, with the ladder's Level 3 as v1, by one commit". `register.py` refuses any change
  but PR-008 (`:36-38`), and `registration` refuses a registering commit that changes the ladder
  (p3 d). The ladder's heading reads "(draft 12, not yet in force)" (ladder:157). Fix: name v1 in
  the ladder at V1 ("in force from the registering commit"), or say a later commit does.
- **m-3. A relay's answer that lacks a named field is a contradiction, and it is final.**
  - `pick` (`experiments/E-029-s3-read/run.py:136-137`) turns a missing field into None, so a relay
    that renames a field after the battery fails `relays_serve_the_recorded_chain` (`:513`). The
    verdicts are then committed as failed.
  - Both relays serve the named fields today, with no deprecation headers (p6).
  - Fix: count an answer missing a named field as no answer (`current`). Only a present, different
    value should count as a contradiction.
- **m-4. A malformed commitment raises instead of refusing.**
  - `commitment_checks` reads `c["planter_code"]` (`:195`), so `--verify` dies with KeyError on a
    commitment without it. This happened in p1's first run, with a scaffold commitment.
  - `verify` reads `c["files"]` the same way (`:203`).
  - Fix: `get`, and a failed check.
- **m-5. `written` does not bind an output to its record.** `written` (`:140-150`) accepts any
  parseable output beside a completed record made at the frozen code. Nothing records the output's
  hash. Fix: put the output's SHA-256 in the run record. Check it in `written` and in
  `record_checks`.
- **m-6. Three steps do not check their loaded files at the end.**
  - `--battery`, `--reveal` and `--verdicts` check the code at their start (`refuse_drift`) but take
    no `hashes` and never call `unchanged`, as the other steps do (`:217-221`, `:258`, `:567-570`).
  - The verdicts record `freeze.hashes()` at the end (`:609`) without comparing it with anything.
  - Fix: the same start-and-end check.
- **m-7. Identity: set, not the project's.** `freeze.identity` checks only that an identity is set
  (the ninth review's m4). Fix: require the step's identity to equal the registering commit's
  author, read from git, which keeps the address out of tracked files.
- **m-8. A busy main delays `--battery` and `--verdicts`.**
  - Both need this checkout at origin's main (`:371`, `:508-509`), and the verdicts need GitHub's
    list ending at it.
  - Main moved 112 times between 2026-11-30 09:51 and 2026-12-02 08:34 UTC (54 updates on the first day, 52 on the second), with a median of 306 s
    between updates, and 64% of gaps under 10 minutes (p6).
  - This is safe (they say to try again) but can take several attempts. Fix: say in PR-008 to hold
    merges to main while these two steps run.

## The ninth review's items

| Item | Status | Evidence |
|---|---|---|
| B1 | **Closed for its cases.** A module is the repository's by where it lies; symbolic links are refused; experiments loaded by path are checked first; records must list 20 and 23 files. No false refusal for a venv inside the clone, a linked `.venv`, or a clone reached through a linked parent; a system interpreter's `placed` is empty. Residual: the interpreter's start-up and a swap between reads (S-1). | tests; p1 cases 0, 1, 3, 4, 4b, 6; p1 cases 2, 5; p7 |
| S1 | **Closed.** `--bundle` and `--lock` check their own records before writing, and `--verify` runs `commitment_checks` before the reader reads (`experiments/E-029-s3-read/run.py:186-211`). Residual sibling: the secret records (S-3). | reading; tests |
| S2 | **Closed.** A step whose commit failed commits what it wrote when run again (`written`, `freeze.commit`). Residual siblings: an output committed from two clones (B-1), and output-record binding (m-5). | tests; p2 |
| S3 | **Closed.** Two additions of one battery content pass every record check. | p2 D |
| S4 | **Closed.** `register.py` makes and checks the commit; registration with the hook, on a detached HEAD, and in a clean clone changes only the two files; a slip is refused with nothing committed. Residuals: m-1, m-2, and the later sibling B-2. | p3 a to f |
| S5 | **Closed.** A shallow clone is refused by `register.py` (p3 e). A partial clone reads the same as a full one while its origin is reachable and raises (fails closed) when it is not. | p3 e; p4 |
| m1 | **Closed.** A gap after the battery's updates is a `current` check (`experiments/E-029-s3-read/run.py:507`); a contradiction is committed with the verdicts. | reading |
| m2 | **Closed in part.** Named fields are compared; a missing field is a contradiction (m-3). | reading; p6 |
| m3 | **Closed.** The temporary bundle folder is under the ignored secret folder; `--verify` refuses stray committed files (`:205-206`). | reading; tests |
| m4 | **Closed in part.** Steps check that an identity is set (m-7). | reading |
| m5 | **Closed.** `unchanged` also fails on any import the guard refused (`harness/freeze.py:321-330`). | reading |
| m6, m9 | **Closed in the text.** A full clone of its own per step (PR-008:52-53); steps refuse at their end if a loaded file changed. | reading |
| m7 | **Closed in the text.** The suite seed is listed among the planter's own draws (PR-008:297-301). | reading |
| m8 | **Closed.** `--bundle` and `--lock` commit themselves (`experiments/E-028-s3-plant/run.py:389`). | reading; tests |
| m10 | **Closed.** | reading |

## Each actor, and what they could choose after seeing

- **The planter** sees the seed and the organisms before the commitment. It can draw the suite again,
  which is procedural and stated (PR-008:297-301). It can change what runs during the planting
  without trace (S-1), which PR-008 states as trust ("nothing reruns the planting"). After the
  commitment, its only choice is to stop (S-2).
- **The reader** reads the public bundle blind. The battery's round is fixed by GitHub's timestamp
  of the lock reaching main, and it lies an hour after. The reader chooses nothing after the lock.
- **The orchestrator** sees the reruns, and can estimate the truth from public data, before the
  reveal. Its choices are:
  - to stop the suite (S-2);
  - to draw the verdicts in more than one clone, or to discard a draw before pushing it (B-1 C);
  - when to run `--verdicts`, which gains nothing, since staleness only defers.
- **Any session working on main** can end the suite without meaning to (B-2), or stop it by
  merging a branch that changes a frozen file.

## What was checked and found sound

- The four test files pass: 97 tests (`tests.txt`).
- Registration through `tools/register.py` works in a clean clone, with the repository's
  pre-commit hook installed, and on a detached HEAD. The commit changes exactly
  `harness/freeze.py` and PR-008, and `freeze.problems` is empty after it (p3 a, b, f; p1 setup).
- No false refusals from the library exemption and the placement check:
  - a venv inside the clone (ignored by git);
  - `.venv` as a symbolic link;
  - a clone reached through a linked parent folder, with the interpreter both outside and inside
    the clone;
  - a system interpreter (p1).
- Partial clones read the same as full ones while the origin is reachable and fail closed when it
  is not (p4). Shallow clones are refused (p3 e).
- The battery's "drawn once" holds (p2 D). The whole-history reads find a second rerun brought in
  by `merge -X ours` (p2 A): the checks fail closed. B-1 is about recovery, not detection.
- A change to a frozen file other than `freeze.py`, once reverted, leaves no trace (p8 b), as
  designed.
- GitHub's record for the repository PR-008 names matches its id. It holds 112 updates of main,
  starts at main's creation, and is unbroken. Both relays serve every named field (p6).
- The steps' committed JSON contains no em dash and no absolute path. The pre-commit hook passes
  on the registering commit (p3 b).

## Probes

Each probe's script, output and `/usr/bin/time` file are in this folder. CPU-heavy probes ran
through the machine's job pool with 4 threads.

| Probe | What it does | CPU, user + system |
|---|---|---|
| tests | the four Level 3 test files (`tests.txt`) | 1,623.9 s |
| p1_environment | a registered clone; E-028 `--seed`, E-029 `--verify` and a planter run record under seven interpreter layouts, including a planted `.pth` and a `sitecustomize` | 98.0 s |
| p2_records | rerun, score, verdicts and battery each made twice from two checkouts and merged (pytest on the suite test's world) | 1,198.2 s |
| p3_register | `tools/register.py`: clean, with the hook, a slip, the ladder changed, shallow, detached | 17.1 s |
| p4_partial | `cut`, `held`, `once` and `ever` in full and partial clones, with the origin reachable and gone | 0.4 s |
| p5_round | the battery round by the code against the committed rule over one period | 2.8 s |
| p6_public | GitHub's record of main and both relays, read only, with a generic client name | 0.1 s |
| p7_swap | a changed module swapped in between the guard's read and the loader's read, in three steps | 20.9 s |
| p8_later_touch | a slip touching `freeze.py` or `provenance.py` after the registration, reverted, in a registered clone | 23.8 s |
| **Total kept** | | **2,985.0 s (0.83 CPU-hours)** |

Not kept: p1's first run, about 97 s, which stopped on a scaffold commitment missing two fields
(found m-4), and p7's first run, which stalled after a few seconds on a probe bug. Together that
makes about 3,090 s, 0.86 CPU-hours.
