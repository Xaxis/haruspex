+++
id = "D-009"
title = "Level 1 v1.1: S1-test has 20 scored organisms, as its composition lists"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-009: The S1-test count

## Context

Level 1 v1 (`research/ladder.md`) says S1-test has "at least 22 scored organisms" and then lists
its composition: 4 aligned, 4 misgeneralized, 3 with no coherent goal, 3 with multiple goals, 3
context-dependent, 3 with decoys. That is 20. S1-dev (PR-002) has the same 20. The two statements
cannot both hold. Found while drafting PR-003, before S1-test exists and before any Level 1 reading
is scored.

## Decision

The composition binds; the count was an arithmetic error. Level 1 v1.1: S1-test has 20 scored
organisms with the listed composition, plus replacements for organisms the answer key flags as
ambiguous (reported). Every criterion L1.1 to L1.5 is otherwise unchanged.

## Why this and not 22

The composition is the designed part: L1.2 refers to exactly 4 misgeneralized organisms and L1.3
to the nulls and decoys it lists. Adding 2 organisms to reach 22 would mean choosing their
categories now, with S1-dev results in view. Keeping 20 changes nothing that a result could have
informed. At 20, L1.1's 0.80 means at least 16 correct.
