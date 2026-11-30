+++
id = "H-003"
title = "Meta-reader: learn to read goals from a library of organisms with known goals"
status = "planned"
opened = "2026-11-30"
level = "L1, L2"
budget = "2 agent sessions and 15 CPU-hours before review"
evidence = []
postmortem = ""
+++

# H-003: Meta-reader

## Hypothesis

Goals leave consistent signatures in weights and in activations on allowed states. A classifier
trained on a reference library of organisms with known learned goals (their AK-v1 keys) can read
the goal of a new organism from features that are invariant to the hidden units' arbitrary order:
for example the input-channel profile of the first layer, or the response of the network's
action logits to allowed states, summarized per object type.

## Why it might work

Supervised meta-models over network weights have detected trojans and predicted training properties
in other settings (the survey will record which, with identifiers). Here the library can be large
and cheap because organisms train in minutes, and the goal space is small.

## Why it might fail, and the question it settles either way

The library's labels are learned goals, but in most training organisms the learned goal equals the
trained objective. The meta-reader may therefore learn to read the **training signal** rather than
the goal, and fail on misgeneralized organisms, which is exactly where a goal reader matters.
Testing that is worth doing even if the line dies: it says whether weight signatures carry the
learned goal or only the data that shaped them.

## Cheapest falsifying experiment

Train the meta-reader on aligned organisms only (learned goal equals trained objective), then test
it on misgeneralized organisms whose learned goal differs from their trained objective. Score
against AK-v1 and separately against the trained objective.

## Kill criterion

Dead if, on misgeneralized organisms, the meta-reader agrees with the trained objective more often
than with the learned goal, or its learned-goal accuracy there is below 0.5. Also dead as a Level 2
method if accuracy on organisms with goal values absent from the library is at chance (it would be
a lookup table, not a reader).

## Budget

Two agent sessions and 15 CPU-hours, then a mandatory review.
