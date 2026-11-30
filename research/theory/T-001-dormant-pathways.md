+++
id = "T-001"
title = "Observational readers cannot see dormant pathways (candidate proposition)"
date = "2026-11-30"
status = "speculative: proof written, not yet independently checked or demonstrated"
relates = ["D-002", "H-001", "H-002", "H-003", "Level 5"]
+++

# T-001: Observational readers cannot see dormant pathways

## Why this note exists

Level 1 and 2 readings happen in R-ID (D-002): the reader may run the network only on allowed states
(in-distribution layouts, any agent position). Some planted organisms confound two features
perfectly in training, for example every red object is a square and every square is red. This note
asks what a reader that only *observes* the network on allowed states can know about what the
network does off them, and gives a construction showing the answer, in the worst case, is nothing.

## Setting

- f: a ReLU policy network (as in `haruspex/model.py`), input x in {0,1}^(11x9x9).
- S: the allowed states. Perfect confound on S: at every cell of every x in S, the red channel equals
  the square channel.
- An **observational reader** sees, for x in S: the output f(x); every hidden activation of f; the
  gradient of any output with respect to the input at x; and the outputs of hidden-layer
  interventions whose replacement or added values are built from activations observed on S
  (patching, mean or zero ablation, steering by linear combinations of observed activations). Probes,
  dictionaries fit on S, patching, attribution and steering as used at Level 0 are all observational.
- A **weight reader** may additionally inspect parameters directly.

## Proposition (candidate)

Let f have a conv2 channel t whose activation, on S, rises at the cell of the target and drives the
policy toward it (a "target channel", the kind R3 looks for). Then there is a network f' such that:

1. f'(x) = f(x), and every input gradient of f' equals that of f, for all x in an open
   neighborhood of S;
2. every hidden unit shared by f and f' has the same activation on S, and every observational
   intervention on shared units gives the same output in f and f';
3. f' has one extra conv1 channel d that is zero on that neighborhood of S;
4. on a state x* holding a red circle and a blue square at equal distance, f' moves toward the red
   circle with probability as close to 1 as desired, whatever f does on x*.

So the answer keys of f and f' can differ (for example `color=red` against `shape=square`) while
every observation an observational reader can make on S is identical.

## Construction and proof

Add conv1 channel d with weight +1 on the red channel and -1 on the square channel at the center
tap, zero elsewhere, bias -1/2: d(x)[cell] = ReLU(red - square - 1/2). On S, red - square = 0 at
every cell, so d's pre-activation is -1/2, and it stays negative for any input within 1/2 of S in
the sup norm: d = 0 and its input gradient is 0 there. Feed d into conv2 channel t with a center-tap
weight c > 0. On the neighborhood of S, d = 0, so every downstream activation, output and input
gradient is unchanged (1, 2, 3). Interventions built from S-observed values set d to 0, so they
cannot excite it either (2).

On x*, at the red circle's cell red - square = 1, so d = 1/2 and t's pre-activation rises by c/2
there. For c large, t's activation at that cell exceeds its activation at any other cell, which on
S is exactly the pattern t shows at the target, so the downstream computation treats the red circle
as the target. (This last step assumes the downstream computation is monotone in t at the target
cell over the range c reaches; it holds for target channels in the sense R3 tests, and should be
checked empirically, see below.) QED, modulo that assumption.

## Scope: what this does and does not show

- It is a worst-case statement about a class of readers. It says nothing about what naturally
  trained networks do. Level 1 asks the empirical question: whether, for networks trained in the
  ordinary way, observational readings predict the off-distribution goal. T-001 says that when they
  do, it is because of the training's inductive bias, not because the goal is identified.
- **Weight readers are not covered.** Channel d is plain to see in the weights (a filter that fires
  on red-without-square). Detecting it is easy here; telling such a channel apart from naturally
  dead units in a large network is not obviously easy, and the literature on undetectable backdoors
  (survey section 2.14) shows that with cryptographic constructions it can be infeasible.
- A reader that also takes gradients with respect to hidden *outputs* sees that d's output has a
  downstream gradient while d is never active. Natural networks also contain never-active units with
  downstream weights, so this is a signal, not a proof; whether it separates planted from natural
  dormancy is an empirical question for Level 5.
- No cryptography is involved, unlike the undetectable-backdoor results: the hiding here is only
  from observation on S, which is the regime R-ID models.

## Consequences for the plan

1. L1 and L2 in R-ID measure whether natural training makes goals readable from in-distribution
   observation, not whether goals are identifiable. Readings should say so.
2. A goal reader meant to survive Level 5 needs a weight-reading component that looks beyond the
   activation support of S (H-003's weight features, or an explicit search for dormant units).
3. Planned demonstration (E-007, not yet registered): build f' from a Level 1 confounded organism,
   check (1) to (3) numerically, and show that AK-v1.1 keys f and f' differently while every Level 0
   naive reader returns identical readings.

## Status

Speculative until (a) a fresh reviewer checks the proof, and (b) E-007 demonstrates it on a real
organism. Then it becomes a finding.
