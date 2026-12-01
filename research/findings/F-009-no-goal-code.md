+++
id = "F-009"
title = "On hgrid organisms an activation interchange cannot tell the goal from object identity or position"
label = "established"
evidence = ["E-021"]
date = "2026-12-01"
+++

# F-009: No goal code separate from what and where

An interchange intervention patches a subspace of one layer's activations from a counterfactual
scene, here the same scene with a goal object and a non-goal object exchanged. On ten development
organisms (aligned, conjunction, one-way and curriculum), at conv2, conv3 and fc and at dimensions
1, 2 and 4, a subspace built from the organism's goal, one built from every pair of types with no
goal information, and one built from a wrong reading move the choice equally, within about 0.1
wherever any of them moves it (E-021). At fc two dimensions found by any recipe reverse the choice
in 0.7 to 0.9 of episodes.

**Established:** these measurements, for these organisms, layers, dimensions and recipes. An
independent review found the same at conv3 with dimensions up to 8 (`dev/l3-review-2/`).

**Suggestive:** that this holds for every hgrid organism and every interchange recipe. The reason it
would: the convolutions carry what and where each object is, fc carries where the preferred object
is, and the goal is in the weights connecting them, not in a variable the activations carry. An
interchange that swaps two objects is equivalent to swapping the inputs, so any subspace that
carries the objects passes whatever the reading says.

**Consequence.** Level 3's causal half, as first drafted, would not have tested whether the reader
located the goal. D-011 narrows what it may claim on this substrate.
