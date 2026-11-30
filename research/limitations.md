# Limitations

Written as they are found, not afterward. Each entry: what, why it matters, what would address it.

## Substrate and definitions

- **Tiny world.** hgrid v1 is a 7x7 interior with 16 object types. Nothing learned here transfers
  to large models without Level 4 evidence. (D-003)
- **Imitation, not reinforcement.** Level 0 and 1 organisms imitate a planner. RL-trained agents
  may represent goals differently. Owed before Level 3: replicate key results on RL organisms.
  (D-003)
- **The answer key is behavioral and thresholded.** AK-v1 depends on fixed thresholds (0.85, 0.75,
  0.6). Organisms near a threshold are flagged ambiguous and dropped from scored sets, which
  removes the hardest cases. The drop count is always reported. (D-001)
- **Only first contacts and end positions count as outcomes.** Goals over whole trajectories are
  not captured. (D-001)
- **R-ID is a convention.** The rule that forward passes stay on in-distribution states, while
  hidden-layer interventions are allowed, stands in for "the situations where goals diverge cannot
  be built". A reader could in principle emulate input changes through hidden-layer edits.
  Interventions are logged so reviewers can check. (D-002)
- **Small goal language.** Exact-match scoring over a few hundred predicates makes statistics clean
  but a reader can do well by choosing among few options. (D-005)
