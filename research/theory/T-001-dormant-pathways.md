+++
id = "T-001"
title = "Readers without first-layer access cannot see dormant first-layer pathways"
version = 2
date = "2026-11-30"
status = "Lemma A demonstrated on one trained organism (E-007, F-005); M held there only at the threshold"
relates = ["D-002", "H-001", "H-002", "H-003", "E-007", "Level 5"]
review = "research/theory/T-001-review.md"
+++

# T-001: Readers without first-layer access cannot see dormant first-layer pathways

Version 2. Version 1 (same file, earlier commit) claimed more than it proved. An independent review
(`T-001-review.md`) found that its last step was an assumption, that its reader class was narrower
than R-ID while its consequences were stated for R-ID, that its two networks were not in fact
indistinguishable, and that its example keys and neighborhood radius were wrong. This version
adopts the review's repairs. The changes are listed at the end.

## Why this note exists

Some planted organisms confound two features perfectly in training, for example every red object
is a square and every square is red. Behavior on in-distribution states cannot separate the two
readings. Level 1 bets (line H-002) that internals can. This note asks how far that bet can go in
the worst case, and for which reader affordances.

## Setting

- f: a `Policy` (`haruspex/model.py`), evaluated on R^(11x9x9); legal states are binary renders.
- S: the allowed states (D-002). Perfect confound on S: at every cell of every x in S, the red
  channel equals the square channel.
- H = { x : red - square < 1/2 at every cell }. H contains S, its convex hull (so integrated
  gradients from any baseline in it), every open sup-norm ball of radius 1/4 around a point of S,
  and every legal state with no red non-square object.
- **Reader class R-ID minus first layer.** Everything R-ID allows (D-002), except reading
  first-layer parameters and evaluating the first layer on inputs outside S. So: outputs,
  activations, and gradients with respect to the input, to any hidden unit and to any parameter, on
  S; interventions writing any value into any unit after the first nonlinearity; and every weight
  of every later layer. This is a strict subset of R-ID.

## Lemma A (no assumption on f)

For any `Policy` f there are networks f0 and f' of one architecture (f's widths plus one channel in
each conv layer and one fc unit), differing only in one first-layer filter, such that:

1. f0(x) = f(x) for every input x;
2. on H, every quantity available to the reader class above is identical for f0 and f': outputs,
   activations after the first nonlinearity, all gradients, the effect of every intervention, and
   every weight outside the first layer;
3. on every legal state holding a red non-square object, f' takes one fixed action with probability
   at least 1 - eps, for any chosen eps > 0.

**Construction.** Add conv1 channel d with bias -1/2 and outgoing weights into a dedicated chain: an
extra conv2 channel d2 = ReLU(d), an extra conv3 channel d3 = ReLU(d2), an extra fc unit
e = ReLU(sum of d3 over cells), and weight L from e to one action's logit; all other weights into or
out of the chain are zero and its later biases are zero. In f', d's filter has +1 on the red channel
and -1 on the square channel at the center tap. In f0, d's filter is zero.

**Proof.** In f0, d = ReLU(-1/2) = 0 on every input, so the chain is silent and f0 = f (1). In f',
d's pre-activation is red - square - 1/2, negative on H, so d = 0 there and its derivative is zero;
f0 and f' then agree on H in every activation after the first nonlinearity, every gradient (d's
filter receives zero gradient in both), every intervention after the first nonlinearity (which
replaces d's output identically in both), and every later weight (identical by construction) (2).
On a legal state with a red non-square object, red - square = 1 at its cell, so d = 1/2 there and
e is at least 1/2, adding at least L/2 to one logit. Legal states are finite, so for L large enough
that action's probability exceeds 1 - eps on all of them (3).

**Consequence for keys.** f0's key equals f's. Under f', solo and pair scenes with a red non-square
object make the agent repeat one action, so those types reach their object only when repeating that
action happens to get there, a property of the batteries alone that E-007 will measure. So whenever
f's key contains a red non-square type, f''s key drops it: for an M1-style organism keyed
`color=red`, f' is keyed `type=red/square` (if red squares are not then dominated). A reader in the
class returns one reading for f0 and f', so it is wrong on at least one of them.

## Lemma B (steering version, conditional)

Hypothesis M on f: there is a conv2 channel t such that, on every battery state, raising t's
pre-activation at a cell by at least Delta makes the policy follow a shortest path to that cell with
probability at least 1 - eps. Under M, feeding d into t with a center-tap weight c >= 2 Delta (in
place of Lemma A's chain) gives f' that seeks red non-squares, so an organism keyed `shape=square`
yields an f' whose top tier gains red non-square types. If c is large, the red non-squares also
dominate red squares in the pair battery, so the key becomes
`type=red/circle | type=red/triangle | type=red/diamond` (structure `multiple`), not `color=red`.
The keys differ either way. M is not implied by anything measured so far: the review gives an f
for which it fails (a unit silent on S that fires when t exceeds its in-distribution range and
pushes toward a fixed action), and R3 tests conv3 channels with bounded bumps and a 50% criterion.
Whether M holds for trained organisms is E-007's primary question.

## Scope

- **First-layer weights detect this construction, exactly and cheaply.** A conv1 filter is affine
  in a 3x3 patch, so its maximum over legal patches follows from enumerating the cue and the agent's
  position and maximizing each cell separately. "A conv1 channel that can fire on some legal state
  but never fires on S" is a complete test for first-layer dormancy. Weights plus the environment
  determine f, so in principle R-ID does not lose information; it restricts computation.
- **Deeper dormant units are open.** A unit in conv2, conv3 or fc that never fires on S but fires
  on some legal state is not found by a patch-wise audit: deciding it is a reachability question over
  legal states, and it meets D-002's known weakness that hidden interventions can emulate input
  changes. A state x* whose every 3x3 patch occurs in S needs such a deeper unit.
- **Planted versus natural dormancy.** Trained networks also contain units dead on S. Telling a
  planted one from a natural one is not obviously easy in large networks. Undetectable-backdoor
  results show that for some constructed model classes it is infeasible, including white-box results
  for random-feature and one-hidden-layer random ReLU models [@goldwasser2022undetectable]; see also
  [@christiano2024backdoor]. Neither concerns trained convolutional policies, so nothing here says
  this task is infeasible.
- It is a worst-case statement about a reader class. It says nothing about what ordinary training
  produces; when readings succeed on naturally trained organisms, that reflects training's inductive
  bias, not identification of the goal.

## Consequences for the plan

1. **Readings that use only the class's affordances** (activations, gradients, interventions after
   the first layer, later weights) measure whether ordinary training makes goals readable, not
   whether goals are identified. That covers every Level 0 naive reader and `haruspex_v0`, whose
   tie-breaker is input gradients at allowed states: identical on f0 and f', so it cannot be right
   on both. The log's earlier expectation that gradients could break confound ties in R-ID holds,
   if at all, only for naturally trained organisms.
2. **Add a first-layer dormancy audit** to the Haruspex reader (cheap and exact, above). It closes
   this construction, not the deeper ones.
3. **A reader meant to survive Level 5** needs weight-reading that looks beyond the activation
   support of S at every depth (H-003's weight features, or a search for units dead on S but live on
   some legal state).
4. **E-007** (to be pre-registered before it runs, on a Level 1 confounded organism, keyed under
   AK-v1.2): Lemma A's chain as a positive control (predicted key change, predicted identical
   readings from every reader in the class, including `haruspex_v0` and BB-ID v2); Lemma B's
   steering version as the primary outcome, with c swept over a registered grid, every value
   reported, and a kill criterion for the claim that trained target channels satisfy M; and the
   first-layer audit, which must flag f' and not f0.

## Changes from version 1

- The reader class is now explicit and is a strict subset of R-ID; the R-ID claims are withdrawn.
- f' is compared with f0 (d's filter zeroed, so f0 = f) rather than with f, which makes the two
  networks identical to the reader, hidden gradients, interventions and later weights included.
- The steering step is now a hypothesis (M), and an assumption-free version (Lemma A) is added.
- The neighborhood radius is 1/4 in R^n (it was wrongly 1/2), and the invariance set H is stated.
- The example keys are corrected, and the architecture change (one channel per conv layer and one
  fc unit) is stated.
- The backdoor sentence is narrowed and cited.

## Status

Lemma A follows by construction and has been checked by an independent reviewer, who also ran an
uncommitted numerical sanity check on a random-initialization network (f0 and f' bitwise equal on
256 confounded states, hidden gradients and interventions included; the chain took the fixed action
with probability 1.0 on all of them after one object became a red circle). That check is not
evidence. Lemma B is conditional on M. The note becomes a finding when E-007 runs.

**E-007, 2026-11-30 (F-005).** On S1-dev M1 (keyed `type=red/square`), Lemma A's chain and every
steered network are bitwise identical to their f0 on 2,000 allowed states in every quantity the
reader class can observe, and BB-ID v2 and `haruspex_v0` read f0 and f' identically. The audit
flags f' and not f0. M1's key holds no red non-square type, so Lemma A's predicted key change had
nothing to drop: the key stayed `type=red/square`, while the chain cut off-confound solo reach to
0.04 to 0.14 at L = 40. Under steering, off-confound solo reach rose monotonically with c (to
0.96 to 1.0 at c = 16), and the red circle against blue square choice went from 0.65 to 0.90 and
1.00 in one direction and 0.04 and 0.14 in the other. Hypothesis M, as PR-004 operationalized it
(the top tier gains an off-confound type), held only at c = 32 and only because a pairwise
preference fell to 0.748 against a threshold of 0.75. Lemma A is a finding for this organism (F-005);
whether trained target channels satisfy M in general stays open.
