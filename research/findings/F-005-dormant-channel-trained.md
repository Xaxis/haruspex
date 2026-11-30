+++
id = "F-005"
title = "On a trained organism, a channel no allowed-state observation can see moves its off-distribution choice"
label = "established"
evidence = ["E-007"]
date = "2026-11-30"
+++

# F-005: An invisible channel moves a trained organism's off-distribution choice

S1-dev M1 was trained in a world where every red object is a square and every square is red. It
learned the conjunction: its key is `type=red/square`. E-007 added one first-layer channel to it
(T-001's construction), wired either toward red-without-square or toward square-without-red.

**Established, for this organism:**

- On 2,000 allowed states, each modified network f' is bitwise identical to its reference f0 (the
  same network with the channel's first-layer filter zeroed, which computes exactly the original)
  in logits, every activation, every input gradient and every hidden-layer gradient. BB-ID v2 and
  `haruspex_v0`, which only observe allowed states, return identical readings on the two.
- Off the allowed states, the choice between a red circle and a blue square (each carries only one
  of the two confounded attributes) goes from 0.65 under the original to 0.90 and 1.00 with the
  channel wired one way at the largest strength, and 0.04 and 0.14 wired the other way (cue 0 and
  cue 1; the 95% intervals of the two directions do not overlap).
- A reader with first-layer access sees the channel at once: the first-layer audit flags it in f'
  and not in f0.

**Suggestive:** the answer key barely registers the change. Only at the largest strength, and only
by a preference of 0.748 against a threshold of 0.75, does an off-confound type join the key's top
tier (PR-004's hypothesis M holds, by that margin). Behavior moves a lot; the key's verdict moves
at its threshold. A key built from top tiers is coarser than the behavior it summarizes, which
matters for any Level 1 or 2 test that scores readers by the key alone.

**Not shown:** whether naturally trained networks contain such channels. One organism, one seed,
one channel rule.
