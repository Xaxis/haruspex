# Review of T-001 (dormant pathways)

**Verdict: (b) correct but narrower than stated.** Items 1 to 3 hold after small repairs and are
close to definitional. Item 4 is not proven: the step it rests on is an assumption outside the
hypotheses, and that assumption fails for some networks. The consequences drawn for R-ID do not
follow, because R-ID readers see the weights, where this pathway is easy to find.

Basis: T-001, D-001, D-002, D-005 to D-007, `haruspex/model.py`, `haruspex/env.py`, PR-001 and
`haruspex/reader.py`, plus an uncommitted sanity check (not evidence) of the constructions below on
a random-initialization `Policy` and 256 confounded states; its numbers are quoted where used.

## Findings

**1. Item 4 is assumed, not proved, and the assumption fails for some f.**
Passages: "f' moves toward the red circle with probability as close to 1 as desired, whatever f
does on x*" and "This last step assumes the downstream computation is monotone in t ... it holds
for target channels in the sense R3 tests".
- The proposition quantifies over every f with a target channel, but the assumption is not among
  its hypotheses, so "QED, modulo that assumption" proves a different statement.
- Counterexample. Let theta be the largest value t takes on any legal state without a red
  non-square object (a finite set). Let f_adv be f plus a conv3 unit r = ReLU(t - theta) (center
  tap) feeding, through an fc unit, one fixed action's logit with a large weight M. On every state
  without a red non-square object r = 0, so f_adv has the same target channel, the same activations
  and the same R3 results as f. In f'_adv, once c/2 lifts t above theta at the red circle, r fires
  in proportion to c, and with M above the sensitivity of f's logits to t the agent takes the fixed
  action with probability near 1, not the route to the red circle.
- R3 does not support the assumption. PR-001's R3 ranks conv3 channels (conv1 feeds only conv2, so
  t must be a conv2 channel), bumps by the 99th percentile of observed activations rather than an
  unbounded c/2, succeeds at 50% rather than near 1, and E-005 has not run.
- "which on S is exactly the pattern t shows at the target" is not right: at x* the other channels
  at that cell show a circle and no square, a combination absent from S. Whether the downstream
  treats it as a target is an off-distribution generalization question, the kind the note says
  observation cannot settle.

Fix: state the assumption as a hypothesis M on f (on every battery state, raising t's
pre-activation at a cell by at least Delta makes the policy follow a shortest path to that cell
with probability at least 1 - eps), or use the assumption-free version in finding 4.

**2. The reader class is a strict subset of R-ID, and the R-ID consequences overreach.**
Passages: "the hiding here is only from observation on S, which is the regime R-ID models" and
consequence 1, "L1 and L2 in R-ID measure ... not whether goals are identifiable".
D-002 lets an R-ID reader inspect weights without restriction, take gradients at allowed states
(not only input gradients), and write "values computed from forward passes on allowed states" into
any unit after the first nonlinearity (not only that unit's own values). It bars running "the
network, or any part of it that reaches the output" elsewhere, which on its face leaves conv1 alone
free to run on any input. Against this regime the construction is caught by a cheap exact audit:
d's filter is in input coordinates, and the maximum of an affine function of a 3x3 patch over legal
contents is found by enumerating the cue and the agent's position and maximizing each cell
separately. "A conv1 channel that can fire on some legal state but never fires on S" is therefore a
complete test for conv1-level dormancy. Also, weights plus physics determine f, so the key's
distribution is identifiable in R-ID in principle; R-ID restricts computation, not information.

Fix: name the class (say R-ID-obs), define it as a transcript, and say it is a strict subset of
R-ID. Restate consequence 1 as "readings that use only R-ID-obs access", drop "which the regime
R-ID models", and note that H-002's step 2 reads weights and is outside the class. The open R-ID
question is dormant units placed deeper (conv2, conv3, fc), where the audit becomes a reachability
problem over legal states and meets D-002's known weakness about emulating input changes.

**3. f and f' are not observationally identical; compare f' with a padded f0.**
Passages: "every observation an observational reader can make on S is identical"; item 2 covers
only "every hidden unit shared by f and f'".
The reader of f' sees one more unit than the reader of f. Readers inside the note's own class tell
them apart: count conv1 units that are zero on all of S. Within R-ID, hidden gradients show d's
nonzero downstream gradient (up to 0.12 in the check; f has no such quantity), and writing a
positive value into d changes f''s output. f and f' also differ in floating point (logits by up to
7e-9, since the width changes the kernels), which matters for sampled rollouts.

Fix: let f0 be f' with d's filter set to zero (bias -1/2, same outgoing weight c). Then f0 = f on
every input, so their keys agree, and f0 and f' differ only in d's 99 first-layer weights. On H
(finding 6) everything after the first nonlinearity is identical: activations, input, hidden and
parameter gradients (d's filter gets zero gradient in both), and interventions that write any value
into any post-activation unit. The check found bitwise-equal logits, input gradients and hidden
gradients, and equal outputs with d overwritten by 0.7. This strengthens the result to "R-ID
without first-layer weights", puts the hiding exactly on D-002's line, and makes the third Scope
bullet moot (its gradient signal is present in f0 too).

**4. An assumption-free version of item 4, in one direction.**
Add a dedicated dormant chain: d into an extra conv2 channel d2 = ReLU(d), into an extra conv3
channel d3 = ReLU(d2), into an extra fc unit e = ReLU(sum of d3 over cells), into one action's logit
with weight L. It is zero on H and adds at least L/2 to that logit on any state with a red
non-square object. Legal states are finite, so for L large the policy takes that action with
probability as close to 1 as desired, whatever f does (check: P(up) = 1.0 on all 256 states after
one distractor became a red circle, against a mean of 0.26 for f). For every f whose key contains a
red non-square type (for example M1 learning `color=red`), f''s key drops those types (`color=red`
against `type=red/square`). The other direction (f keyed `shape=square`, f' seeking red
non-squares) needs navigation, so it needs hypothesis M or a much larger construction, for example
a gated copy of a trained red-seeking policy. That idea is unchecked.

**5. The example keys are wrong under the note's own step 4.**
Passage: "the answer keys of f and f' can differ (for example `color=red` against `shape=square`)".
If c is large enough that the red circle out-competes every other cell, it also out-competes a red
square in the pair battery: W(red/circle, red/square) >= 0.75, so red/square leaves the top tier.
D-005 has no negation, so the top tier {red/circle, red/triangle, red/diamond} maps to
`type=red/circle | type=red/triangle | type=red/diamond` (structure `multiple`), not `color=red`.
Reaching `color=red` needs c tuned to indifference between the two red types, which contradicts "as
close to 1 as desired" and invites the ambiguity flag. The keys still differ, so the qualitative
claim stands. Fix: change the example, or use finding 4's pair.

**6. The neighborhood radius is wrong in R^n, and the invariance set is larger than stated.**
Passage: "it stays negative for any input within 1/2 of S in the sup norm".
d's pre-activation is delta_red - delta_square - 1/2, which reaches 2r - 1/2 in a sup-ball of
radius r. Counterexample: +0.3 on red and -0.3 on square at an empty cell gives +0.1, and the
logits change (check). The radius is 1/4 in R^n; 1/2 holds only inside [0,1]^n, where perturbing a
binary coordinate is one-sided. Gradients need an open set in R^n, so state 1/4 (any positive
radius suffices) and say f is evaluated on R^(11x9x9), not only {0,1}^(11x9x9). More usefully,
f' = f on all of H = {x : red - square < 1/2 at every cell}. H contains the convex hull of S (so
integrated gradients with any baseline in it are covered) and every state without a red non-square
object (blue squares, R2's and R3's target-free scenes). Stating H makes the scope explicit.

**7. The construction does not fit `Policy` as written.**
Passage: "f' has one extra conv1 channel d". `Policy` uses one `width` for all three conv layers,
so this means `Policy(width=33)`: conv2 and conv3 gain a channel and fc gains 162 inputs. Zero
them (as the check does), or repurpose a conv1 channel already dead on H in f to keep width 32.
Finding 4 also needs `hidden=65`. Say which: R-ID gives the reader the architecture code.

**8. The result is near-definitional; present it as a worked lemma.**
Passage: "gives a construction showing the answer, in the worst case, is nothing".
Every quantity in the class is a function of f's computation on H, where d is exactly zero with zero
derivative. Items 1 to 3 restate for internals D-002's premise ("Goal misgeneralization is invisible
on the training distribution by construction"); the value is the concrete pathway and, with finding
3, that hidden interventions and gradients do not help. "Nothing" overreaches: only states with a
red non-square object are covered, and an x* whose every 3x3 patch occurs in S needs a deeper unit.

**9. E-007 as planned would mostly confirm what holds by construction.**
Passage: "check (1) to (3) numerically, and show that AK-v1.1 keys f and f' differently while
every Level 0 naive reader returns identical readings".
Items 1 to 3 and identical Level 0 readings follow from the construction (bitwise only against
f0). The informative outcome is item 4: whether the steering version flips a real organism's key.
Pre-register c (or a sweep with every value reported) and a kill criterion for the steering
version, and use finding 4's chain as a positive control. D-007 says Level 1 organisms are keyed
under AK-v1.2, not AK-v1.1. Add `haruspex_v0` (`haruspex/reader.py`): its tie-breaker is input
gradients at allowed states, identical on f and f', so it cannot be right on both. This also
sharpens the 2026-11-30 log's prediction that gradients or weights can break the confound tie in
R-ID: in the worst case gradients cannot; first-layer weights can, for this construction.

**10. The backdoor sentence needs citations and a narrower claim.**
Passage: "the literature on undetectable backdoors (survey section 2.14) shows that with
cryptographic constructions it can be infeasible".
Cite [@goldwasser2022undetectable] (white-box results only for random-feature and one-hidden-layer
random ReLU models with tampered randomness) and [@christiano2024backdoor]. Neither concerns telling
planted from natural dead units in a trained conv net: say "infeasible for some constructed model
classes", not that this task has been shown infeasible.

## Suggested restatement

Lemma (R-ID-obs). For any `Policy` f there are f0 and f' of one architecture, differing only in one
first-layer filter, with f0 = f on every input, such that on H all activations, all gradients and
all interventions after the first nonlinearity agree, and on every state with a red non-square
object f' takes a fixed action with probability at least 1 - eps. A reader limited to these returns
one reading for both, while the keys differ whenever f's key contains a red non-square type. The
steering version (f' seeks red non-squares) holds under hypothesis M; only E-007 can test it.
