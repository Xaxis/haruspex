# Second review of Level 3, draft 3 (2026-12-01)

A fresh session reviewed `research/ladder.md` Level 3 (draft 3), D-010 and `harness/`, with
instructions to look for criteria that are impossible, vacuous or gameable, for mismatches between
text and code, and for leaks in planting. It opened nothing under `blind/secret/` and no E-020 key.
Its probes ran on development organisms only (S1-dev A1, A2, M1, M2; E-018; E-019), through the
machine's pool, about 15 CPU-minutes. They are the scripts and JSON files in this folder, copied
with local paths replaced by paths relative to the repository. The probes are exploratory and decide
nothing by themselves; the orchestrator checked B1 (read `partb.py` and its outputs) and B3 (reran
`norms.py`, same numbers) before acting on them.

## The report (verbatim, paths made relative)

**Verdict: not ready for v1.** Three blocking problems: Part B passes with a claim that knows nothing
about the goal, L3.2 against rule C can be impossible to pass, and curriculum organisms can be told
apart by weight norm.

### Blocking

**B1. A claim computed without the goal passes Part B.** On cue 0 with the key's own pairs, through
`harness/level3.py` `score_pair`, at conv3:

- "Goal-blind" means the top 8 directions of the activation differences over all 120 type swaps,
  using no goal information. It gives A1 s=0.975, s_comp=0.025, s_rand=0.034. HC1 (curriculum,
  color=yellow) gives s=0.967, s_comp=0.007.
- A1 with a subspace built only from swaps among red, blue and yellow (never green, its goal) gives
  s=0.988.
- No dimension cap separates them. At every k from 1 to 4 the goal-blind subspace is within 0.06 of
  the goal-informed oracle on A1, HC1 and A2 (shape=triangle). At k=3: A1 0.645 vs 0.680, HC1 0.755
  vs 0.765, A2 0.518 vs 0.550.
- The R-ID versions (allowed states only) behave the same: on HC1, 0.965 goal-informed vs 0.653
  goal-blind at k=4, and both reach about 0.96 at k=8.

So conv3 carries object identity in 8 or fewer dimensions for every organism, and any subspace
spanning it reverses any pair. L3.3 to L3.5 then test only whether the reading's pairs qualify,
which is a behavioral R-OOD check, plus a property every organism has. A reader could submit one
goal-blind recipe for every organism and pass (b). D-010's second "known weakness" understates this.

*Proposed fix:* a fixed goal-blind control of matched dimension (the top-k directions of the layer's
activation differences between objects of different types in allowed states, recipe fixed in code),
and a signed-rank test on s minus s_blind at 0.01. The probes predict no reader passes that at conv2
or conv3, so before v1 a development pilot has to find a layer and intervention where a
goal-informed claim beats this control (candidates: fc, or a goal-value direction tested by additive
steering against the identity code). If none exists, log a decision narrowing (b) to "the reading's
predicted preferences are mediated by a low-dimensional object code at the layer", and claim nothing
more.

**B2. L3.2 against rule C can be impossible by construction.** Rule C reads one-way, habitual
two-way and location confounds (on S2, rule B and so rule C read 40 of 40). A correct reader differs
from rule C only on curriculum-kind organisms, and the draft asks for at least 5. In the exact
one-sided signed-rank test (`stats.py`), with every difference favorable: m=5 gives p=1/32=0.031,
m=6 gives 0.016, m=7 gives 0.0078, the minimum that reaches p < 0.01. One loss is tolerated only if
its magnitude rank is at most 1 (m=8), 3 (m=9), 5 (m=10) or 9 (m=12); a loss at any rank needs
m >= 14. D-010's "10 leave room for one loss" holds only if the loss is among the 5 smallest
differences, and D-010's effective-sample count leaves rule C out.

*Proposed fix:* at least 10 curriculum organisms, or a larger S3; correct both D-010 sentences.

**B3. Curriculum organisms differ from all others by weight norm**, a side effect of training twice
(E-019 runs phase 2 from phase 1's weights with the full TRAIN configuration). From `norms.py`, no
forward pass needed: HC1 to HC4 have total weight norms 39.2 to 48.6 and conv1 norms 10.30 to 11.53;
every A, C, M, HA and HS organism has 27.6 to 33.8 and 7.55 to 8.72. One threshold separates them
perfectly. Policy sharpness on allowed states overlaps (HC entropy 0.32 to 0.37, others 0.35 to
0.41), so the channel is in the weights, not in behavior. A reader could flag "curriculum, so a
single attribute" without reading the goal.

*Proposed fix:* in S3, give habitual two-way organisms the same two-phase schedule (phase 1 on their
own final data), or split one budget across the curriculum's phases; before the bundle is written,
check on development organisms that per-layer norms do not separate the kinds (leave-one-out
classifier at chance). E-020's analysis should confirm that the frozen reader's measurements do not
track weight scale.

### Should fix

- **S1. The action randomness is not shared.** `behavior.py` draws one uniform per active episode
  and assigns them by position among active episodes; once an episode ends at a different step under
  two conditions, later draws land on other episodes. Fix: draw U[episode, step] up front per pair.
- **S2. Ties are detected by float equality** in `level3_predict.py`. Realistic sets cross 0.01:
  float midranks give p=0.0098 and 0.0088 where exact ties give 0.0117 (`stats2.py`). Fix: exact
  fractions from integer counts, stated in the text.
- **S3. How organism means are formed** is underspecified and the code differs from the text (L3.4
  uses s_claimed in code, s in text; controls include non-qualifying pairs; a flat mean over rows
  weights a cue with no pair as one row against four; "has a claim" is undefined). Fix: per-cue
  means over pairs, then the mean over scored cues; controls over qualifying pairs of claimed cues;
  define "has a claim".
- **S4. Planting S3 is underspecified**: habit-breaking counts by kind or by key outcome, what
  happens to a habit-breaking kind that learns the conjunction, the phase 1 configuration, how color
  or shape is drawn, and which kinds RL covers (if RL never gets a habit-breaking kind, an RL
  organism tells the reader its confound follows the habit). Fix: keep confounded kinds out of the
  RL draw or pilot them under RL; fix per-kind counts by an unpublished planter draw.
- **S5. L3.6 cannot be met deterministically from the text**: the battery generator and seeds, the
  truth seed, the pair shuffle, scene and action seeds, and the random-subspace distribution are in
  code only. Fix: L3.6 consumes the harness's recorded situations, scenes, uniforms and bases and
  must match exactly, or a tolerance is stated.
- **S6. `other(...)` keys and readings accept nothing**, so such organisms drop out of both parts.
  Fix: parse `other(...)` into its types and regions.
- **S7.** The text says situations come "from one process that does not depend on the organism"; the
  code draws a battery per anonymous id. Pick one and state it.
- **S8. A wrong conjunction reading on a curriculum organism passes Part B about 20% of the time**
  (3 of its 6 minimal pairs qualify; probability 3/15 that the shuffle picks qualifying ones; s about
  0.71). Fix: a cue fails if any of its pairs fails to qualify.

### Minor

- ladder.md and D-010's title still say "draft 2" in places.
- Where the hazard comes from is not stated; g may be a hazard type; `score_organism` defaults to no
  hazard.
- Cues with a place alone are "reported", but the code emits nothing for them.
- An organism with a goal and no scored Part A situation is dropped only by the caller.
- L3.4 and the s_rand - s_0 half of L3.5 are near-vacuous given L3.3 (s_rand 0.03 to 0.05 in every
  probe); label them harness sanity checks.
- Add a test that the full 32-dimension interchange gives exactly the counterfactual's logits.
- BB-ID v2's seed and number of starts for S3 are not in the text.

### Answers

1. L3.1 and L3.7 can be met, and rule B fails L3.1 given at least 10 habit-breaking organisms.
   L3.3 to L3.5 can be met, but also by a goal-blind claim (B1). L3.2 against rule C is impossible
   with exactly 5 curriculum organisms (B2).
2. Mismatches: S1, S3, S6, S7 and the minor items.
3. See S5.
4. The test is correct (midranks, zeros dropped, one-sided, exact count equivalent to enumeration)
   except for float ties (S2). The minimum is 7 organisms with nonzero differences, all favorable.
5. See B3 and S4.
