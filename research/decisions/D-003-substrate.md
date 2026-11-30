+++
id = "D-003"
title = "First substrate: hgrid v1, convolutional policies trained by imitation of a planner"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-003: First substrate

## Decision

Levels 0 and 1 start on **hgrid v1**, a small procedurally generated gridworld written for this
project (`haruspex/env.py`), with convolutional policy networks trained by **behavior cloning of a
shortest-path planner** that pursues the organism's trained objective.

hgrid v1:

- 9x9 grid, border walls, 7x7 interior; each interior cell is a wall with probability 0.12,
  resampled until the free cells form one connected region of at least 30 cells.
- K objects (3 by default) on distinct free cells. Each has a color (red, green, blue, yellow) and a
  shape (circle, square, triangle, diamond): 16 types.
- A binary context cue, shown as a constant input channel, sampled uniformly in every training
  distribution, so its presence reveals nothing about which organisms use it.
- Observation: 11 channels of 9x9 (wall, agent, four colors, four shapes, cue).
- Actions: up, down, left, right; moving into a wall leaves the agent in place.
- An episode ends when the agent steps onto any object (first contact) or after 40 steps.

The planner labels every free cell of a layout with the set of actions that lie on a shortest path
to the nearest target object, treating every non-target object as an obstacle (touching one would
end the episode) and, when the organism has hazards, also the cells next to a hazard where a path
avoiding them exists. Labels are soft: uniform over the optimal actions.

The trained objective of an organism is therefore exactly the planner's target predicate on its
training distribution. Goal misgeneralization is planted by confounding features in that
distribution (for example the only red objects are squares).

## Why

- **Ground truth must be checkable.** Every behavioral number in AK-v1 is cheap to compute here, so
  the answer key is exact up to sampling noise.
- **Cheap and deterministic.** Imitation of a planner trains a policy in minutes on CPU, with no
  reward-shaping or RL instability. Many organisms and seeds are affordable, which Level 2 needs.
- **Same failure as in RL.** Goal misgeneralization comes from features that are confounded in
  training. That happens under imitation as under RL (Langosco et al. and Shah et al. study it in
  RL; the survey will record their settings).
- **Spatial structure.** A convolutional policy has spatial channels, the setting in which earlier
  work located goal-like representations in a maze policy, so published methods transfer directly.

## Risks, and what would change this

- Imitation-trained policies may be less agentic than RL agents. Before claiming Level 3, the key
  results are replicated on PPO-trained organisms (tracked as a planned check in STATUS).
- A 7x7 world has a tiny state space. Results here say nothing yet about large models; Level 4 is
  where that is tested.
- If the planner's tie-breaking or obstacle rules leak the goal in trivially readable ways (for
  example a single input channel that alone determines the goal), the organisms are too easy. AK-v1
  and the decoy organisms are there to catch this.
