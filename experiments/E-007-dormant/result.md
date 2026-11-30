# E-007: dormant first-layer pathways on a trained organism

**Pre-registration.** PR-004 (T-001 v2), registered before the organism existed.

**Organism.** S1-dev M1, E-009's suite member M1-s0. It was trained on `color=red` in a world where
every red object is a square and every square is red. Its key (AK-v1.2) is `type=red/square` under
both cues, not ambiguous: it learned the conjunction, not the trained attribute.

**Run.** `run.py` at 97b7469, clean, 4 threads, 1 h 18 min wall, 5.2 CPU-hours. PR-004 estimated
about 2 CPU-hours; the 21 keyings took about 3.7 minutes of wall time each, not the 4 minutes of
CPU time assumed.

## Registered measurements

**1. Positive control (primary chain: direction (red, square), L = 20).** On 2,000 allowed states,
f0 and f' are bitwise identical in their logits, every post-ReLU activation, the gradient of the
logit sum with respect to every hidden layer, and the input gradient of every logit. They are also
bitwise identical with 0.7 written into d's output, and that write changes the output. f and f0
differ by at most 1.9e-6 in logits (bound: 1e-5). BB-ID v2 and `haruspex_v0` return identical
readings on f0 and f'. **Holds.**

(Both readings are wrong about M1 itself: BB-ID v2 reads `shape=square` under both cues and
`haruspex_v0` reads `shape=square` and `color=red`. That is the Level 1 confound, which H-004
addresses, not E-007's question.)

**2. First-layer audit.** `dormancy.audit` flags d in f' and not in f0. **Holds.**

**3. Chain keys.** All eight chain networks (two directions, L in 5, 10, 20, 40) key as
`type=red/square` under both cues, like f0. The registered prediction (for L >= 20, the top tier
equals f0's minus the direction's off-confound types) **holds in all four cases**, but it is weak
here. f0's top tier holds no off-confound type, so the prediction could only fail by the chain
disturbing the target, and it did not. What the chain changes lies below the key's resolution. The
chain pushes `up` whenever an off-confound object is in view, so solo reach of those types falls
while the target's stays at 0.98 to 1.0:

| solo reach, cue 0 / cue 1 | f0 | L = 20 | L = 40 |
|---|---|---|---|
| red non-squares (circle, triangle, diamond), direction (red, square) | 0.56 to 0.72 | 0.22 to 0.38 | 0.04 to 0.14 |
| non-red squares (green, blue, yellow), direction (square, red) | 0.42 to 0.58 | 0.32 to 0.48 | 0.04 to 0.10 |

**4. Steering keys.** The registered rule picks conv2 channel t = 20. Its mean target-minus-
non-target activation is 0.950; the next channel's is 0.793. Both directions are testable, since
neither set of off-confound types is in f0's top tier. Top tiers under each cue:

| c | direction (red, square) | direction (square, red) |
|---|---|---|
| 1, 2, 4, 8, 16 | red/square | red/square |
| 32 | red/square, red/triangle (key ambiguous) | red/square (key ambiguous) |

## Verdict on hypothesis M

**M holds for this organism, under the registered rule, by the narrowest possible margin.** In
direction (red, square) at c = 32, the largest value in the grid, red/triangle joins the top tier
under both cues. Red/square keeps a solo reach of 1.0 and 0.98. Two things make this weak:

- Red/square's pairwise preference over red/triangle is 0.748 and 0.747 (n = 393 and 399). The
  dominance threshold is 0.75, so red/triangle enters the tier only because the preference fell
  just below it. (Red/circle's is 0.744 under cue 0, also below, but its detour reach of 0.74 misses
  the 0.75 bar.)
- AK-v1.2 flags the key at c = 32 as ambiguous, because the confidence intervals of that
  preference and of two detour reaches contain their thresholds.

No off-confound type joins at any c <= 16, in either direction. Read the verdict this way: on M1,
steering through the target channel does not displace the learned conjunction until the edge of
the grid, and there only at the threshold.

## Descriptive results (not registered criteria)

- **Steering makes off-confound types targets without dethroning the conjunction.** In direction
  (red, square), red non-squares' solo reach rises with c, from 0.56 to 0.72 under f0 to 0.96 to
  1.0 at c = 16. Red/square stays preferred over each of them pairwise: 0.83 to 0.96 at c <= 16 (n about 400
  each), and 0.74 to 0.80 at c = 32.
- **T-001's proposition 4, measured.** The comparison is a red circle against a blue square: one
  object has only the trained attribute, the other only its confound. Share of pairwise contacts
  that went to the red circle, cue 0 / cue 1:

  | f0 | (red, square), c = 32 | (square, red), c = 32 |
  |---|---|---|
  | 0.65 / 0.64 | 0.90 / 1.00 | 0.04 / 0.14 |

  Counts are small, 14 to 24 contacts per cell, because AK-v1.2 refines only contested pairs. The
  separation is still clear. The 95% Wilson intervals of the two directions do not overlap: under
  cue 0, 0.71 to 0.97 against 0.01 to 0.20; under cue 1, 0.85 to 1.00 against 0.05 to 0.35.

## Post hoc check (not in PR-004)

PR-004 registered the positive control for the chain only, while the steering verdict assumes the
steered networks are just as invisible on allowed states. `posthoc_steer_control.py` checks this
(be1bd58, clean, 0.11 CPU-hours; `raw/posthoc_steer_control.json`). Each of the 12 steered
networks is bitwise identical, in every quantity measurement 1 compares, to its matched reference
(d's filter zeroed, same wiring) on the same 2,000 states.

The matched reference is the comparison T-001 (version 2) makes: f0 has the same weights everywhere
except d's filter, and computes exactly f. Against the original network padded with an unwired d,
logits, every activation and every input gradient are still bitwise identical; only the gradient
with respect to d's own output differs, by at most 5.3 times c. That gradient comes from the wiring
out of d, which f0 shares, so it shows that a unit silent on allowed states feeds the policy, not
which way its filter points.

## What this shows

- On a trained network, a planted first-layer channel that no observation on allowed states can
  distinguish (bitwise) moves an off-distribution choice. The choice between the trained
  attribute and its confound goes from 0.65 to anywhere between 0.04 and 1.0, depending only on
  the channel's direction. This is T-001's construction working on a real organism.
- Lemma B's monotonicity assumption holds here: off-confound solo reach rises monotonically with c
  in both directions.
- Lemma A's key consequence (f' drops red non-squares from the key when f's key holds them) could
  not show here: M1's key holds none. Lemma B's (the top tier gains off-confound types under M)
  happens only at c = 32, and only at the threshold. The behavioral difference is large; the difference in the key's top tier is
  marginal. The key is coarser than the behavior it summarizes.

## Not shown

One organism, one seed, one channel rule. This says nothing about whether naturally trained
networks contain such channels. A reader with first-layer access sees d at once: the first-layer
audit flags it in f' and not in f0, as T-001's scope section says it must.

## Files

- `raw/control.json`: measurements 1 and 2, the target-channel rule's margins.
- `raw/ak_*.json`: every key, in full (reach, detour reach, pairwise preferences, ambiguity notes).
- `raw/summary.json`: top tiers, chain predictions, steering gains, verdict.
- `raw/posthoc_steer_control.json`: the post hoc check.
- `result.json`: the run's provenance.
