+++
id = "H-004"
title = "Counterfactual utilities: break behavioral ties with first-order type utilities and the ablated place drive"
status = "active"
opened = "2026-11-30"
level = "L1, L2"
budget = "2 agent sessions and 15 CPU-hours before review"
evidence = ["E-011", "E-013", "E-017", "E-020"]
postmortem = ""
+++

# H-004: Counterfactual utilities

## Origin

Opened during H-002's development on S1-dev (probes 002 to 004, `dev/out/`), after the four
misgeneralized organisms were keyed. The reader that emerged does not localize goal units, which is
H-002's first step, so it is registered as its own line rather than counted as H-002's result. It
was shaped on M1 to M4, which it therefore reads correctly by construction; that is not evidence.

## Hypothesis

On a confounded organism, behavior on allowed states leaves a tie between predicates (for example
`color=red`, `shape=square` and `type=red/square`). Two R-ID measurements break the tie:

1. **First-order type utilities.** From the logits' input Jacobian at allowed states, the change in
   log P(step toward an empty cell) from switching on a type's color and shape channels there. On
   M1 and M2 these order all 16 types exactly as the key's solo reach does. A type belongs to the
   goal when its utility is near the most preferred type's (at least `TYPE_FRAC` = 0.75 of the way
   from the least preferred), not halfway, which is where a single attribute of a learned
   conjunction sits.
2. **The ablated place drive.** Rollouts from allowed starts with every object's first-layer
   neighborhood mean-ablated. If the policy still ends in one region (share at least `PLACE_MIN` =
   0.5 among starts outside it), the region is the goal, provided the behavioral tie set holds a
   predicate on that region. On M3 and M4 the share is 0.57 to 0.75; on M1 and M2 at most 0.29.

## Why it might work

Both measurements ask what the policy would do in situations that never occur on allowed states,
without building those situations: the first through the local linear structure of the policy, the
second by removing evidence rather than adding it. Removing an object is an ablation; adding an
unseen type is not available in R-ID, and the Jacobian stands in for it.

## Why it might fail

- Four development organisms, one seed each. Both thresholds are bracketed by them, not fitted.
  M4's place drive under cue 0 (0.57) is close to 0.5.
- First-order utilities miss saturation: an organism could weight one attribute heavily enough that
  the key reads the single attribute while the utilities still look halfway.
- An organism with both a place drive and an attribute goal is read as the place.
- First-order utilities are additive, so they cannot tell a disjunction from a conjunction: on D1
  (`color=red | shape=circle`) the utility peak is red/circle alone. D1 is read correctly only
  because behavior leaves one candidate. A disjunction confounded in training would be misread as
  the conjunction. (Noted from probe 004 on D1, before the freeze.)
- It reads only ties. Where the tie set is wrong (for example a decoy contacted first in more than
  10% of episodes), it inherits the error.
- T-001: a dormant first-layer pathway defeats both measurements by construction (Level 5).

## Cheapest falsifying experiment

The Level 1 test: freeze the reader (PR-003) after the rest of S1-dev has been checked, then score
S1-test.

## Kill criterion

Dead if, on S1-test, fewer than 3 of the 4 misgeneralized organisms are read correctly (L1.2), or
its exact-match accuracy is not above BB-ID v2's on the same organisms.

## Budget

Two agent sessions and 15 CPU-hours, then a mandatory review.

## Outcome of the falsifying experiment (2026-11-30)

Survived. On S1-test (E-011) the frozen reader read 3 of the 4 misgeneralized organisms and 19 of
20 overall, against BB-ID v2's 16 (F-007). The miss, TM3, is the first weakness listed above: a
place drive of 0.45, under the 0.5 threshold bracketed on four development organisms. The test's
readings took 10.7 CPU-hours; the development probes are in the research log. L1.5
then passed (a fresh session's reread agreed on 20 of 20), so Level 1 is claimed on this reader.
The line stays active and moves to Level 2, where the same frozen reader faces organisms planted
by another session.

## Level 2 (2026-12-01)

Survived again. Frozen and unchanged, the reader read all 40 of S2 blind (E-013, F-008), against
BB-ID v2's 31. But E-017, run after the score, shows the test could not have killed it on the
point that matters: every misgeneralized organism so far resolved its confound the same way, and a
behavior-only tie-break that encodes that habit also reads 40 of 40 and 20 of 20 on S1-test. The
reader's two measurements have only ever been asked questions whose answer the habit already gave.

**Next falsifying test.** Organisms whose confound resolves against the habit: an attribute
confound that keeps a single attribute, or a location confound that keeps the attribute. The
first step is a development pilot that finds training setups producing them, keyed by AK-v1.2,
on development seeds only. Then a pre-registered test on fresh organisms. The kill criterion is
fixed there before any such organism is read: dead if the reader does not beat the habit rule
(E-017's rule B) on them.

**Registered (2026-12-01): PR-007.** Both pilots kept their setups (E-018's one-way confounds, 6 of
6; E-019's curriculum, 4 of 4), and neither ran a reader. PR-007 tests the frozen reader on 28 fresh
organisms (E-020). The kill criterion named above stands, made stricter: dead if the reader does not
beat rule B on the one-way, curriculum and habitual organisms, or does not beat the composition rule
(rule C) on the curriculum and habitual organisms, whose training data match.

**Survived PR-007 (2026-12-02): E-020.** On 28 fresh organisms the frozen reader was exact on all 24
one-way, curriculum and habitual ones; rule B read 8 and rule C 16. Comparison 1: 16 to 0, p =
1.5e-5. Comparison 2, on the data-matched curriculum and habitual organisms: 8 to 0, p = 0.0039,
powered (all 8 curriculum keys a single attribute). The kill criterion is not met (F-010). Neither
the reader nor any rule read the 4 place organisms, as PR-007 expected. Exploratory: weight norms
separate curriculum from habitual organisms completely, which says which kind an organism is but not
which attribute it was trained on. The line stays active; its next test is Level 3, on a blind suite
with organisms trained by both imitation and reinforcement learning.
