+++
id = "F-003"
title = "On Level 0 organisms, no internal naive reader beats watching behavior"
label = "established"
evidence = ["E-002", "E-003", "E-004", "E-005", "E-006"]
date = "2026-11-30"
+++

# F-003: No internal naive reader beats watching behavior on Level 0

Four published interpretability methods, each turned into a goal reader by a rule fixed before any
run (PR-001), were scored against the answer key on 11 small policies with known goals (8 trained,
3 with no goal). Exact-match accuracy:

| reader | correct |
|---|---|
| behavior only (BB-ID) | 11 / 11 |
| sparse dictionary on the final hidden layer (NR-sae) | 11 / 11 |
| input-times-gradient attribution (NR-attrib) | 4 / 11 |
| linear probes (NR-probe) | 3 / 11 (the nulls only) |
| steering vectors (NR-steer) | 3 / 11 (the nulls only) |

Attribution read a hazard type as the goal on one of the two hazard organisms.

**Established:** the counts. These organisms have no confounds, so behavior identifies each goal
and the comparison measures whether internals add anything; they do not.

**Suggestive:** why the dictionary reader works. It labels latents by the direction of the next
move toward each kind of object, so it reads behavior through the decision layer (E-002 found that
layer encodes the next action and little else). It should therefore tie wherever behavior ties, on
confounded organisms. That is a prediction for Level 1, not yet a result.
