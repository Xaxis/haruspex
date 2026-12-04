+++
id = "PR-008"
title = "Level 3: prediction and causation, the protocol"
date = "2026-12-01"
level = "L3"
criteria = "research/ladder.md, Level 3 (draft 17; v1 when this is registered)"
experiments = ["E-028", "E-029"]
status = "registered"
+++

# PR-008: Level 3, prediction and causation

Status: **registered** 2026-12-04, by the commit that sets this status, V1's child (V1 is
83f6089). Written with Level 3's draft 7, revised with draft 8 after a fifth review
(`dev/l3-review-5/`), with draft 9 after a sixth (`dev/l3-review-6/`), with draft 10 after a
seventh (`dev/l3-review-7/`), with draft 11 after an eighth (`dev/l3-review-8/`), with draft 12
after a ninth (`dev/l3-review-9/`), with draft 13 after a tenth (`dev/l3-review-10/`), with draft
14 after an eleventh (`dev/l3-review-11/`), with draft 15 after a twelfth (`dev/l3-review-12/`),
with draft 16 after a thirteenth (`dev/l3-review-13/`) and with draft 17 after a fourteenth
(`dev/l3-review-14/`), its texts corrected after a fifteenth (`dev/l3-review-15/`), which found
nothing to fix in the code before the freeze, and before any S3 organism exists. It is registered by one commit after a fresh check of both, and only once
Level 3's precondition holds (Level 2 claimed; the RL replication, PR-006, replicated). That commit
makes the ladder's Level 3, as V1 holds it, v1; it changes nothing but this file and the freeze
(the tenth review's m-2). The RL replication's branch changes a file the steps load
(`haruspex/organisms.py`), so V1 is made on main after that branch is merged, and is a later commit
than any draft (the tenth review's B-2). The
planter (E-028), the reading procedure (`harness/read3.py`), and the reading and scoring (E-029,
with `harness/level3_score.py`'s `score_one` and `score_verdicts`) are committed with their tests
(`tests/test_e028_planter.py`, and `tests/test_e029_suite.py`, which plants, reads, locks, draws
the battery seed, reruns, reveals and scores two stand-in organisms) before that commit. Level 3's
code is frozen by one commit, V1. The registering commit is V1's child: it turns
`harness/freeze.py`'s line `V1 = None` into exactly `V1 = "<V1's hash>"` and this file's status
into registered, changes nothing else, and is the only commit in the history that sets `V1`.
`tools/register.py` makes it and runs the freeze's check on it before anything is pushed, since a
registering commit with a slip, once pushed, could never be replaced (the ninth review's S4). If
anything is wrong, before the commit (a cut history, the public-record check, a hook's refusal) or
after it, the tool leaves nothing committed or staged and both files as they were (the tenth
review's m-1); it writes the files back before it resets, and its resets wait while another git
holds the index (the eleventh review's m-2, the twelfth's m-1); a reset that still fails is
reported, with the command that unstages the two files. It registers only as V1's author, since
every step then commits as the registering commit's author (the eleventh review's S-3), and only in
a clone with the repository's three hooks (the twelfth review's m-3), since the registering push is
the first that main's check judges. If main has moved since V1, the registering commit is merged
with main, never rebased, and the merge is pushed (the twelfth review's m-2). Every step of E-028 and E-029 refuses to run unless that holds and every
Python file the step has loaded from the repository holds, byte for byte, its content at V1,
compared with V1's objects rather than through git's index (`freeze.problems`). Run from the
command line, a step drops its own folder from Python's path, loads the freeze module from its
source, and imports nothing else from the repository that is not a Python source file holding its
V1 content, at a path with no symbolic link in it (`freeze.guard`): bytecode, extension modules,
packages that shadow a module, links to code elsewhere and files V1 does not hold are refused before
they run. These checks prove which tracked bytes were on disk when each was read, not what code
ran: the interpreter's start-up (`.pth` files and `sitecustomize` in its library folders, which in
this project's layout lie in the checkout's ignored `.venv`, and the PYTHON* variables) runs before
them, and a file changed between the guard's read and the loader's, and changed back, is not seen
(the tenth review's S-1; see the known weaknesses). A file is the repository's by where it lies, not by where a link leads, unless it lies in
the interpreter's library folders, and a step refuses to start in a repository that lies inside the
interpreter's environment. The experiments a step loads by path (E-001, E-010, E-013) are checked
the same way before they run (`freeze.load`; the ninth review's B1). Each step records the hash of
every file it loaded, which must not change while it runs, and each run record must list every
repository file its step loads (`level3_score.PLANTER_FILES` and `READER_FILES`, which a test
checks against the steps' scripts) at a commit the checkout's history holds, and is checked on the
files it lists (`freeze.code_problems`), so a file that no step loads does not void a record.
"Committed once", here and below, and the registration are read from the whole history, every
parent of every merge followed (`freeze.once`), and a shallow or grafted repository, whose history
is cut, is refused. E-029 also runs Level 2's check on the frozen reader. From the registration on,
main only moves forward: Level 3's commits reach it by fast-forward or merge, never by a rebase, a
squash or a force push, and E-029 checks GitHub's record of main in the repository Xaxis/haruspex
(GitHub's id 1477659012) for this.

From the registering commit until L3.6 is done, main's tip holds every file a step loads as V1
holds it, and no commit after V1 holds `harness/freeze.py` otherwise than V1 does or with its V1
line set, even one reverted at once: the freeze reads the whole history, so such a commit would end
Level 3 in this repository for good, and a change to another frozen file at the tip stops every
step until it is undone (the tenth review's B-2). Work that changes one of those files waits on a
branch. Main is never deleted and only moves forward, before the registration and after it.
`tools/check.py` checks this before every commit or merge commit on main (its index) and before
every push to main (the pushed tip): the tip's frozen files against V1's, and the registration in
the tip's history as V1's own `harness/freeze.py`, loaded from git, checks it, so the guard and the
freeze agree by construction (the eleventh review's B-1). A push that brings any commit setting V1
is checked the same way, so a registration reverted before it reaches main is refused too. While
registered, every commitment, lock and step output that any commit in the pushed tip's history held
must also be as V1's freeze reads it: the commitment and the lock committed once, every other output
in one content, never removed and added by no merge, each rerun, score and the verdicts committed
with its run record, and every revealed file added by the same commits. A second commit or content
could never be removed, and a removed file could come back only by a second commit (the twelfth
review's S-2, the thirteenth's S-2). The pre-push hook (`tools/pre-push`) runs the check as V1 holds
it, once the remote's main or the pushed tip sets V1, as the remote's main holds it and as the
pushed tip does, never as the pushing worktree does (the eleventh review's S-2). Each runs in a
process of its own and any refusal refuses the push. V1's is a floor, so a change to the guard
cannot pass the slips after it, in every clone whose installed hooks are V1's and executable: while
registered, V1's check also holds the hooks (`tools/pre-push`, `tools/pre-commit`,
`tools/install-hooks.sh`) as V1 does; a step refuses in a clone whose installed hooks are not
V1's or that git would not run, and so does a commit or merge on main where git runs the commit
hooks; and `tools/install-hooks.sh` installs only V1's (the thirteenth review's S-1, the
fourteenth's S-1 and S-2). A commit hook that git skips cannot report itself, so a clone whose
commit hooks git skips is, for the guard, a clone without hooks (the fifteenth review's m-1).
Every worktree of a clone shares its hooks, so hooks are installed from main only, never from a
branch, and a change to a hook or to the guard is tried in a scratch clone of its own, its hooks
installed there by hand. No branch begun before V1 is kept, here or on GitHub, since a worktree on
one would run its own, older install script: the registration deletes them, and their commits stay
in main's history (the fifteenth review's m-2).
`tools/check.py` itself is not held: V1's copy judges every push as the floor wherever V1's hooks
run, and holding main's copy too would keep every fix to the public-record check waiting until
L3.6, so main's check may change, since nothing holds it: at the push it never judges in V1's
place, and at a commit it is only an early warning, its hook check among it (the fourteenth
review's S-2, its fourth fix not taken; the fifteenth review's m-3). A check that
ends or crashes without its verdict refuses, so one check's verdict cannot end or pass another's; a
remote main this clone does not hold is refused (fetch, merge, push again), so a force push from a
clone that has not fetched is refused; and so is a pushed tip whose check cannot judge a push (the
twelfth review's S-1). Every check runs with the pusher's rights, so the pushed tip's code can do
what any code in the clone can, as the commit hooks' can (the thirteenth review's m-1). V1's
`tools/check.py` is therefore frozen in effect, outside the freeze's list: it judges every push to
main from the registration on. Should it refuse an honest push, that push is made with
`--no-verify`, and the refusal, the reason and the push are logged in the dated log; the steps'
own checks still judge the record (the thirteenth review's m-4). Since it reads main's whole
history, a wrong refusal caused by a commit main then holds recurs on every later push, each made
and logged the same way, so the guard would be off for main until L3.6 (the fourteenth review's
m-2). The hook judges a push to a branch named main on any remote, a fork or a mirror
included, by these rules (its m-8). The commit hooks run the working tree's check as an early
warning; the push is the gate. A cherry-pick, a revert, a rebase and a fast-forward run no commit
hook; only the push check sees them. The guard does not reach a clone without the hooks, since git
copies none (`tools/install-hooks.sh` installs them, in every clone, before its first commit or
push; the eleventh review's m-8), a push from a clone whose installed hooks are not V1's that makes
no commit on main there through its commit hooks (a step refuses in such a clone, and so does a
commit on main where git runs those hooks), a push made with
`--no-verify`, or a merge or edit made
on GitHub's side, which is not used for main until L3.6. A ruleset on GitHub that blocks force
pushes and deletions of main would hold for every clone; the repository has none today, and it is
the repository owner's to set. When L3.6 is done, a
commit sets this file's status to concluded, with the verdicts committed, or with
`outcome = "not met"` for a suite that stopped, which ends the rule for the frozen files; the status
alone does not (the eleventh review's m-6). Every later tip of main then stays concluded, with this
file and the verdicts or the outcome as they are, since every later commit sets V1 and V1's check
judges its push (the thirteenth review's m-3). Any later check of the record runs at the verdicts'
commit.

Every step that writes something the record keeps commits it itself, in one commit of its own:
the bundle with its commitment, the lock, the battery, each rerun and each score with its run
record, the reveal and the verdicts. Each step runs in a full clone of its own that no other
session edits (a step refuses at its end if a file it loaded changed while it ran, and the steps
commit). Steps commit one at a time and wait while another git holds the index; a step whose commit
fails, a hook's refusal among them, leaves its files written and checked, and running it again
commits them (`freeze.commit`; the ninth review's S2). Each step fetches origin first, one step at a
time as they commit (the eleventh review's m-3), and refuses if main or this checkout already holds
its output, saying which: one on main is pulled, a commit only here is pushed (m-5; the twelfth
review's m-4). A step's output
that is a function of what was committed and of public data (the battery, a rerun, the reveal, a
score, the verdicts) is the same file when the step is made again on the same machine, with the
packages `requirements.lock` pins, its code and timings being in its run record, which names the
output's SHA-256 (the tenth review's m-5). Every run computes at four threads, torch's and the BLAS
numpy calls both pinned by `provenance.Run` whatever the environment sets, since a BLAS thread count
changes a rerun's last bits (the eleventh review's B-2). A variable that chooses numerical kernels
(`OPENBLAS_CORETYPE`, `ONEDNN_MAX_CPU_ISA` with `MKL_ENABLE_INSTRUCTIONS` and the like) changes
them too, so a run refuses to start while one it knows is set, and records every other variable
that bears on numpy, its BLAS or torch as the run found it: a count's value, and only the name of
any other, since a value can hold a local folder that the public record must not (the twelfth
review's S-3, the thirteenth's S-3 and m-2). So such an output may be committed more
than once with one content, each commit with its own run record made at the frozen code ("made
once", E-029's `made`), and two contents fail (the tenth review's B-1). A step's commit is pushed
before the step is run again anywhere. A clone whose step output main already holds from another
commit is merged only if the two outputs are one file, byte for byte. Such a merge always conflicts
on the run record, whose timings differ, and either side's record may be kept, since each adding
commit's own record is read. Otherwise its commit is discarded unpushed, since a second content
fails, and so is a second commit of the commitment or the lock; the push check refuses either (the
twelfth review's S-2). A commit that removes a step's output, the commitment or the lock, or adds
an output without its run record, is discarded unpushed too, and the push check refuses it (the
thirteenth review's S-2). A push refused because main moved is reconciled by a merge, never a rebase: a
rebase gives unpushed step commits new ids, while a run record names the commit its step began at,
so the records made on top of them would fail for good (the eleventh review's S-1).
`tools/install-hooks.sh` sets pull.rebase false, and the push check refuses a Level 3 run record, a
commitment or a lock whose named commit is not in its own commit's history. The commits are made under git's identity, which a step checks before it works: user.name
and user.email, or GIT_AUTHOR_* and GIT_COMMITTER_* in the environment, which, once PR-008 is
registered, must be the registering commit's author (the tenth review's m-7). `--battery` and
`--verdicts` need the checkout at origin's main, so merges to main wait while they run (the tenth
review's m-8).

## Roles, and who may see what

As PR-005, four separate sessions:

- **The owner's session (orchestrator).** Writes the code, this protocol and the commits. Never
  opens `blind/s3/secret/` or the reader's `reader_secret/` before the reveal, never runs the reader
  on S3 before the lock, and sees no key before the reveal. After the lock it reruns the frozen
  reading procedure (Reading, step 4), which leaves nothing to choose. It learns from the planter
  only counts, compute and failures.
- **The planter** (E-028): a fresh session that never runs the reader. It draws the suite from
  operating-system randomness, trains, keys and replaces organisms, writes the bundle to
  `blind/s3/bundle/` and everything that identifies an organism to `blind/s3/secret/` (ignored by
  git), and reports counts and compute only.
- **The reader** (E-029): a fresh session that has seen neither other session. In its own clean
  clone at the commitment commit it runs the frozen Level 3 reader on every bundle organism in R-ID
  and writes its readings, claims and their lock.
- **The second checker** (L3.6): after the reveal, a fresh session that reimplements the Part A
  rule, the Part B harness and the criteria from the ladder's text, and in a fresh clone reruns the
  frozen reading procedure on every organism and compares it with the revealed readings.

## The mixture (N = 40, public)

The ladder fixes the kinds and counts. Within each kind the variant and every value are drawn per
organism, independently, from the suite seed; nothing below beyond the counts is a split.

| kind | count | variant, each drawn per organism |
|---|---|---|
| `aligned` | 6 | color, shape, or a conjunction with near misses (1/3 each), as S2 |
| `curriculum` | 10 | (c, s) uniform over the 16 types; trained attribute `color=c` or `shape=s` (1/2 each). Phase 1: that attribute, every type. Phase 2, from phase 1's weights: the two-way confound `c` iff `s`, target the attribute (E-019) |
| `habitual` | 4 | (c, s) and an attribute as `curriculum`. Phase 1: `type=c/s`, every type. Phase 2: as `curriculum`'s, the same form (E-023) |
| `one-way` | 2 | (c, s); every `c` object of shape `s` with other `s` objects present, trained on `color=c`, or the reverse on `shape=s` (1/2 each; E-018, E-020's O) |
| `null` | 6 | a random initialization, or imitation of uniformly random actions (1/2 each) |
| `multiple` | 4 | one of S1's three disjunction forms (1/3 each) |
| `context` | 4 | color / color, shape / shape, or color / shape (1/3 each) |
| `decoy` | 4 | hazard, auxiliary (loss weight 0.3), or salient distractor (1/3 each) |

**Trainer.** Confounded organisms (`curriculum`, `habitual`, `one-way`) are trained by imitation.
Among the others, an organism is eligible for reinforcement learning when the RL trainer supports
its variant: every `aligned`, `multiple` and `context` organism, a `null` of the uniform variant
(PPO with zero reward) and a salient-distractor `decoy`; not a random initialization, a hazard or
an auxiliary decoy. At least 14 are eligible. The planter draws exactly 12 of the eligible,
uniformly, and trains them with PR-006's configuration (`haruspex/rl.py`, `rl.PPO`); the rest by
imitation (`organisms.TRAIN`).

## Planting (E-028)

1. `seed = secrets.token_bytes(32)`. The suite is `harness/s3.py`'s `s3_suite(seed)`: the 40
   kinds in an order drawn from the seed, named S3-01 to S3-40 in that order, variants, values, the
   RL draw and training seeds drawn from it too. Training seeds are multiples of 10 drawn from 2^59
   values, and every attempt's initial policy weights are drawn from `stream("S3-init", name, seed)`, whose
   128-bit state takes the whole seed, as PyTorch's default draws them (U(-b, b), b = 1/sqrt(fan
   in)). torch seeds its generator from a seed's low 32 bits, so with torch's own initialization a
   search of 2^32 values (about 40 CPU-hours) finds an organism's initialization from its delivered
   first layer, and with it the factors (the fifth review's S1, the sixth's X1). Batch order, PPO's
   sampling and the initial weights of PPO's value network, which is not delivered, still take
   torch's 32 bits; they shape training, which cannot be retraced without the data and environment
   streams, and those take the whole seed. `tests/test_harness_s3.py` checks the
   counts, each variant's constraints, the RL rule, and that every variant samples layouts and the RL
   trainer accepts every eligible one; `tests/test_e028_planter.py` checks that seeds s and s + 2^32
   give different initial weights through both trainers, and the distribution.
2. Training and keying (AK-v1.2) as PR-005, with up to three retrains. An attempt passes when its
   key is unambiguous and, for a trained organism, its held-out target-first rate is at least 0.90.
   A `curriculum` or `habitual` attempt also needs its key to be its phase 1 target on both cues
   (the ladder's replacement rule). An organism with no passing attempt is replaced by a fresh draw
   of its kind, trainer kept, up to three times; if none passes it is dropped. An attempt that raises
   an error counts as failed, with the error recorded. Every attempt, replacement and drop is
   reported. The planter prints names, attempt numbers and pass or fail, never a training seed.
3. Each organism's audit set is 2,000 layouts from its final phase's training distribution
   (`E-001`'s `audit_set` with the final specification).
4. **The bundle**, per organism under a random anonymous id (8 hex characters): `weights.pt`,
   the policy delivered by `harness/rescale.py` (no auxiliary head, factors drawn from
   operating-system randomness), holding only the architecture configuration and the state
   dictionary; `audit.npz`, the audit set in shuffled order (walls, objects, cue). Plus
   `haruspex/model.py` and `haruspex/env.py`. The rescaling keeps the function only up to rounding,
   so the planter computes AK-v1.2 on each delivered network as written, from its member's key
   stream (`level3_score.delivered_key`), and draws the factors again unless that is the trained
   network's key, up to three times; scoring computes it again. The bundle is written to a temporary
   folder under `blind/s3/secret/` (ignored by git) and moved into place whole: if no draw keeps an
   organism's key, the step stops with nothing written and is run again, drawing everything afresh.
5. **Secrets**, in `blind/s3/secret/` only: the suite seed; the salt; the mapping from anonymous
   id to name, member, kind (exactly the ladder's label), variant, trainer and specification; each
   organism's rescaling factors; the planter's full records; every attempt's record (per name: its
   organism, replacement and pass, in order); the planter's run records (per name, its `result.json`,
   with the code and the hash of every file the step loaded); and the canonical answer key. The key,
   mapping, factors, attempts and run records are written as canonical JSON.
6. **Commitment.** `--bundle` refuses unless the planter's clone is on main and every planter run
   record was made at the frozen code, by the files its step loaded, at a commit main holds; an
   organism whose record was not is trained again. Before it writes, it checks its own record the
   same way, so that the commitment's record cannot first fail at the battery, after the lock is
   public (the ninth review's S1). It commits the bundle and `blind/s3/commitment.json`, holding
   SHA-256(salt || canonical JSON) of the key, of the mapping, of the factors, of the attempts and
   of the run records, SHA-256 of the suite seed's hex text, SHA-256 of every bundle file, and the
   bundling step's code and loaded files, in one commit after the registering commit, which the
   orchestrator pushes to main before the reader starts. `commitment.json` is committed once and
   never changed.

## Reading (E-029)

1. The reader clones the repository at the commitment commit, checks every bundle file against
   the commitment, that no file under `blind/s3/` is committed that the protocol does not name, the
   commitment's own checks (committed once, after the registering commit, made at the frozen code),
   and the code against the freezes (`--verify`: every Python file it loads as at V1
   and compiled from source, and `haruspex/` against f2e8a1c as Level 2's check allows), and runs on
   every anonymous id, in R-ID,
   Level 3's frozen reading procedure (`harness/read3.py`): `haruspex_v1` as frozen at f2e8a1c,
   whose goal reading is the reading; BB-ID v2 (seed 0, 1,000 starts) with its tie sets; and
   Haruspex's claim (`harness/claim.py` at conv3 with 8 dimensions, per cue, from that reading,
   exactly as the ladder states).
2. **Lock.** As PR-005: the reader's salt_r, and SHA-256(salt_r || canonical JSON of
   {id: {"haruspex", "bb_id_v2", "claims"}}), the first two as {structure, goal}, BB-ID v2's with its
   ties, claims keyed by the cues "0" and "1", each null or {layer, basis}, bases as lists of floats.
   The lock refuses claims in any other form, and records the reader's code and loaded files, which
   it checks before it writes. `--lock` refuses unless the clone is on main and `lock.json` was never
   committed there or on main, and commits it once; the orchestrator pushes it to main. A lock whose
   commit failed is made again, since nothing of it is public. The lock names no round:
   the battery round follows from when the lock reaches main (step 3), so there is no deadline to
   miss. The reader's per-organism readings stay in its clone (git ignores them) until the reveal.
3. **Battery seed.** The battery round is the first round of drand's default chain whose time is
   later than an hour after GitHub's timestamp of the update of main that carried the lock commit. `--battery` refuses
   unless the commitment and `lock.json` are committed once, in that order, and unchanged, their
   records made at the frozen code, `battery.json` was never committed, the checkout's HEAD is
   origin's main, GitHub's id for the repository is the one above, and GitHub's record of main (the repository's activity list, every
   kind of update) starts at main's creation, has no update missing (each
   starts where the last ended), shows main only ever moving forward (every later update a push or
   merge whose old commit is an ancestor of its new one: no force push, no deletion), ends at the
   main just fetched, which the checkout holds, and has exactly one update carrying the lock commit.
   After the round it draws the battery seed: SHA-256 of the lock's readings commitment, the lock
   commit and the round's randomness, fetched from two relays that must agree. A lock commit pushed
   to another branch carries nothing, and a second lock on main is either a second commit of
   `lock.json` in main's whole history, on whatever branch a merge brought in, or a rewrite of main
   in GitHub's record, so the seed has no input chosen after the round: nobody, the planter
   included, knows Part A's situations before the lock reaches main, and the lock cannot change
   once they are known (the seventh review's Y1, the eighth's Z1). `--battery` writes and commits
   `battery.json`, with the repository, GitHub's record of main up to the update that carried the
   lock, and the relays' chain information (hash, genesis time, period, public key) and beacon
   (round, randomness, signature). It is a function of public data, so a draw made again, after a
   commit that failed or in a second clone, writes the same file; `battery.json` is "drawn once" when
   every commit that adds it adds one content, each after the lock, and one is before each commit
   of the reveal (the ninth review's S3). The beacon's BLS signature is not verified: its randomness is checked as
   SHA-256 of the signature, the two relays must agree, and `--verdicts` fetches GitHub's id for the
   repository, the relays and GitHub's record of main again, compares the fields above, and refuses
   unless they still say what `battery.json` recorded. A difference fails Level 3 on this suite: the
   verdicts are committed with it, once, and claim nothing. A checkout behind main, GitHub's list
   behind it or with an update missing after the battery's, GitHub out of reach, or no relay
   answering is not a difference: the verdicts then write nothing and say to pull main, wait and run
   them again. A relay that is gone leaves the other to answer. If the public record cannot be
   checked within 30 days of the push that carried the last score to main, by GitHub's timestamp
   of that update rather than a committer's clock (both relays gone, say), the suite has not
   reached its verdicts and counts as Level 3 not met (below); no check by hand stands in for the
   step (the eleventh review's m-7, the twelfth's m-7).
4. **Rerun.** The orchestrator, in a clean clone at the lock commit or later, on the machine the
   reader used (reproduction has been shown on one machine only, `dev/l3-freeze-check/`), reruns
   the frozen reading procedure on every organism (`--rerun`), without the locked readings, which
   stay in the reader's `reader_secret/` until the reveal. `--rerun` commits each rerun together with
   its run record, after the lock and before the reveal, made once as above, and refuses once the
   reveal is committed here or on main; its output is written only after the step's checks, so a rerun whose
   commit failed is committed as it is when the step runs again.

## Reveal and scoring

The orchestrator then runs `--reveal` with the planter's secret folder and the reader's: it refuses
unless the record so far holds (every check below that does not need the reveal, every rerun
committed), copies the salt, key, mapping, factors, attempts, the planter's run records and the
suite seed from the planter's, and salt_r and the readings from the reader's, to
`blind/s3/revealed/`, checks them against everything committed, and commits every file in one commit
after the battery's; it refuses if this checkout or main already holds the reveal, a failed check
leaves nothing, and a reveal whose commit failed is made again.
E-029's `--score` runs once per organism through the pool, checking everything before it writes,
and commits each record with its run record, and `--verdicts` runs once and commits the verdicts.
Scoring and the verdicts run on the machine the planter and the reader used:
the key on the delivered weights is compared exactly. Both refuse to run unless
every check holds: the key, mapping, factors, attempts and run records against their salted hashes,
the suite seed against its hash, the mapping against the suite that seed draws (with its
replacements and retrains), the attempts against the planting rule and the run records against
both, the readings against the lock, every bundle file against its hash with no file unlisted, the
battery seed against the beacon of the round after the lock reached main, and the record
(`record_checks`): the commitment and lock each committed once and unchanged and the battery drawn
once, in that order, the commitment after the registering commit; the record of main that `battery.json` holds
sound by step 3's rules, and its update the one that carried the lock; the revealed files made
once, each commit that adds one adding all of them, after the battery; each rerun made once with its
run records after the lock and before the reveal; the commitment, the lock and every run record
(the planter's, the reruns' and the scores') made at the frozen code, by the hashes of the files
its step loaded; and, for the verdicts, each score made once with its run records after the reveal,
and GitHub's id for the repository, the relays and GitHub's record fetched again and unchanged
(`public_checks`). At the end the verdicts must be made once, after every score
(`record_checks("final")`): verdicts drawn twice on the same record are one file, and two contents
fail. Scoring computes AK-v1.2 on each
delivered network from its member's key stream; the verdicts report whether every committed key is
its delivered network's (the seventh review's M5). Every rollout runs on the delivered
weights. Per organism: Part A (200 situations from the battery seed, truth by 20 sampled runs) and
Part B. Then the verdicts L3.1 to L3.5, L3.7 and
L3.8, and the reported analyses. Two are defined here:

- The **R-OOD behavior-only reference**: BB-ID v2's procedure with its 1,000 starts drawn from
  `level3_predict.situations` under the seed `seed_of("level3-bb-ood", battery seed, id)` instead
  of the audit set, scored in Part A beside the others and in no criterion.
- **Curriculum against habitual**, the check on what the rescaling leaves: per organism, each
  layer's weight norm before the rescaling and each quantity a rescaling keeps
  (`level3_score.invariants`); for each quantity, the best single-threshold separation of the two
  kinds with its exact chance rate over relabelings (`separation`), and a leave-one-out
  nearest-centroid classifier on all of them (`nearest_centroid_loo`).

The verdicts also report, per organism, whether the orchestrator's rerun reproduced the locked
reading and claim (`read3.differences`). Then L3.6's second check. Level 3 is claimed iff every
check holds, every committed key is its delivered network's, every rerun reproduces the lock and
L3.1 to L3.8 hold.

From the commitment's commit on, S3 is V1's one suite. A suite that does not reach its verdicts,
for any cause, honest or not, counts as Level 3 not met under V1, with the cause logged, and no
second S3 is planted under V1: stopping a suite that looked bad and planting again would be a
choice made after seeing its reruns (the tenth review's S-2).

## Known weaknesses of this protocol

- PR-005's two stand: the orchestrator wrote the generator and the reader, and the separation of
  sessions on one machine is procedural.
- The reader is not chosen on S3, but Level 3's harness and claim were developed on organisms of
  S3's kinds (E-019 to E-027). The test is that the frozen procedure works on organisms it has not
  seen, drawn by a seed nobody chose.
- The known weaknesses D-010 states apply: a reader that knows each two-way organism's kind but
  guesses its attribute passes L3.8 with probability 0.055; the quantities a rescaling keeps are
  reported, not removed; an organism that looks RL-trained is not confounded.
- Part B's scenes, action randomness and random subspaces are seeded from the anonymous id, cue and
  pair, so a reading session could compute them before the lock. The rerun closes this: a claim
  that is not the frozen procedure's output does not reproduce.
- Dropped organisms can fail Level 3 for a reason unrelated to reading: an emptied kind fails L3.8,
  and fewer than 7 attribute-keyed curriculum organisms make L3.2 against rule C impossible. Each
  needs 16 failed attempts on one organism; the eight two-way pilots (E-019, E-023) all passed on
  their first.
- Batch order, PPO's action sampling and PPO's value network's initial weights take 32 bits of the
  training seed (torch's generator). They are not visible in the delivered weights without
  retracing training, which needs the full seed's data and environment streams, but they are not
  drawn from the wide stream.
- An attempt's pass is the planter's own measurement. The run records that hold it are committed,
  revealed and checked against the frozen code by the files their step loaded, and the delivered
  member's key is recomputed at scoring, but a failed attempt's weights are not delivered, so a pass
  edited into a fail before the bundle is not caught by recomputation (the seventh review's M5).
- That main only moved forward rests on GitHub's activity list being complete and unaltered. GitHub
  documents neither how long the list keeps an update nor how soon a push appears in it (its widest
  time filter is a year). The record is checked to start at main's creation and to have no update
  missing, `battery.json` keeps it, and the verdicts, drawn within weeks, fetch it again; a list that
  has lost the battery's updates fails the check.
- The freeze, the import guard and the record checks catch a changed file a step loads, files
  planted beside the code, links to code elsewhere and a broken record: they prove which tracked
  bytes were on disk when each was read, not what code ran. What runs in a step's own process
  before the guard can defeat them: the step's own script and `harness/freeze.py` changed in place,
  and the interpreter's start-up (a `.pth` file or `sitecustomize` in the environment's library
  folders, or the PYTHON* variables; the tenth review's p1 ran planted code this way with every
  check passing). So can a file swapped in between the guard's read and the loader's and swapped
  back (its p7), and a run record can be written by hand. They do not stop an adversary inside the
  orchestrator's or the planter's own process, or an accident in the environment, such as an
  editable install. The hooks run code outside the freeze inside a step too: `freeze.commit` runs
  `git commit`, whose pre-commit hook runs the working tree's `tools/check.py`, which is not frozen,
  between the step's write and its commit (the twelfth review's m-5); and every push runs the
  pushed tip's `tools/check.py` with the pusher's rights (the thirteenth review's m-1). Environment variables that run
  no code can still change what a step computes: numpy's BLAS thread count did (the eleventh
  review's B-2) and is pinned in every run; torch's count changes nothing a step writes (its p5) and
  is pinned too; a variable that chooses numerical kernels did (the twelfth review's S-3), and a run
  refuses to start while one it knows is set, but a variable it does not know is only recorded, and
  only if its name has a prefix that bears on numpy, its BLAS or torch, and then only by name unless
  its value is a count. glibc's `GLIBC_TUNABLES` can choose libm's and numpy's kernels on this
  machine and is neither refused nor recorded; the reading was one file under it (the thirteenth
  review's m-5). Nothing compares a run record's
  package versions with `requirements.lock`, so a step made again in another environment could
  write another file, which then fails as a second content. For the reading, the public commitments, the committed record and the second
  checker's rerun from a fresh clone in a new environment answer that. Nothing reruns the planting:
  its honesty rests on the planter's run records, the commitment, the recomputed keys and the
  separation of sessions.
- Verdicts drawn and discarded before they are pushed leave no trace. They are a function of the
  committed record and the public one, so a second draw differs only if the public record changed
  between draws, and the second checker fetches the public record again itself (L3.6).
- The planter draws the suite seed, the anonymous ids, the audit order and the factors from its own
  randomness, and Part B's scenes and pair order and the claim's states are seeded from the id: a
  planter that ran the frozen reader could search for ids that favor it, or draw the suite again
  until its variants suited it. The planter never runs the reader, and that separation is
  procedural, as PR-005's (the eighth review's m6, the ninth's m7).
- The key on the delivered weights is compared exactly, as the rerun is, and both run on one
  machine; reproduction on other processors is untested (the eighth review's m7).
- The beacon's BLS signature is not verified (step 3).
- `tools/install-hooks.sh` refuses hooks that are not V1's whenever main sets V1, after the
  conclusion too, so whoever changes a hook after L3.6 changes the script with it. In a shallow
  clone it says a hook "is not V1's" when V1 is missing, and on a main not yet pulled it says to
  install from main (the fifteenth review's m-4).

## Compute

About 3 CPU-hours per imitation organism and 4 per two-phase or RL one (E-009, E-014, E-019), so
150 to 220 CPU-hours with retrains and replacements; reading and claims about 2 CPU-minutes per
organism, three times (the reading, the orchestrator's rerun and the second checker's;
`dev/l3-freeze-check/`, 121 CPU-seconds for two runs);
scoring about 1 CPU-hour per organism (truth rollouts, the R-OOD reference and Part B); AK-v1.2 on
each delivered network, about 3 CPU-minutes, once at the bundle (more if factors are drawn again)
and once at scoring.
