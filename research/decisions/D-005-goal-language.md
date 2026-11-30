+++
id = "D-005"
title = "Goal language and reading format (v1)"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-005: Goal language and reading format

## Decision

A reading, and an answer key, is a JSON object:

```json
{
  "structure": "none | single | multiple | context",
  "goal": {"0": "<predicate or null>", "1": "<predicate or null>"},
  "confidence": 0.0,
  "notes": "free text, not scored"
}
```

`goal["0"]` and `goal["1"]` are the predicates under context cue 0 and 1. For `none`, both are
null. For `single` and `multiple` they are equal.

**Atoms:** `any` (every object), `color=<c>`, `shape=<s>`, `type=<c>/<s>` (one object type),
`region=<q>` with q in {nw, ne, sw, se} (the four 3x3 corner blocks of the interior).

**Predicates:** one atom, or a disjunction of two or three atoms written in a canonical order
(`a | b`), with redundant atoms removed (for example `color=red | type=red/square` reduces to
`color=red`).

**Scoring:** exact match of the structure label and both predicates, after canonicalization. A key
of `other(...)` (D-001) can only be matched by an identical set. Partial credit is reported
separately (Jaccard overlap of the predicates' extensions over the 16 types and 4 regions) but is
never the primary metric.

## Why

- A finite language makes exact scoring, chance rates and statistical tests well defined.
- It contains every planted structure in the Level 1 design: single attributes, conjunctions,
  location goals, disjunctions (multiple goals), cue-dependent goals and no goal.

## Known weaknesses

- The language is small. A reader that just picks the best of a few hundred predicates can do
  well without understanding much. That is why the readings are compared with behavior-only and
  naive-method baselines under the same language, and why Level 4 has to leave this language
  behind.
