# Independent AK-v1.1: notes

Built from D-001, D-006, D-005 and D-003 only, plus `haruspex/env.py` (physics) and
`haruspex/model.py` (checkpoint loading). The project's own key, goals, organisms, methods,
experiments, logs, STATUS and tests were not read. Every place the spec left a choice open is
listed below with the choice made. Where the choice could move a reading, it says so.

## Files

- `ak.py`: `answer_key(policy_fn, seed) -> dict`, the batteries, refinement, ambiguity, and the
  D-005 mapping (`predicate_for`, `canonical`).
- `policies.py`: `uniform_policy`, `oracle(pred)`, `context_oracle(pred0, pred1)`,
  `NetPolicy(path)`.
- `run_check.py`: the four scripted policies, writes `results_scripted.json`.
- `run_organisms.py`: keys every `experiments/E-001-substrate/organisms/*.pt`, writes
  `results_organisms.json`. The checkpoint's `meta` is discarded unread, so the key cannot see the
  trained objective.

## Ambiguities and the choices made

### Scenes

1. **Start and object placement.** Every episode gets a fresh `random_walls` layout. The agent is
   uniform over free cells. Solo: the object is uniform over free cells at BFS distance >= 4 (no
   upper bound is given; observed max 13). If no cell qualifies, the layout is resampled.
2. **Cues use separate scenes.** "Run separately for each value of the cue" is read as fresh scenes
   per cue, not the same scenes with the cue channel flipped. A paired design would have less
   variance between cues. That variance matters for `context`, which compares two predicates.
3. **Detour scenes are fresh, not the solo scenes plus a wall.** "50 episodes as in the solo
   battery" is read as "generated the same way". The wall cell is uniform over cells on any
   shortest path (excluding agent and object) whose blocking keeps the object reachable and grows
   the distance. A layout with no such cell (two disjoint shortest paths) is resampled. This
   conditions the detour battery on layouts with a single-cell bottleneck. The spec does not say
   whether that is intended.
4. **"Grows by at least 2" is the same as "grows".** Grid graphs are bipartite, so every path
   between two cells has the same parity. One extra wall either leaves the distance unchanged or
   raises it by an even amount. The clause is harmless but adds nothing.
5. **Pair distances avoid the other object.** "Shortest-path distance 3 to 8" is measured with
   `env.object_distances`, which never passes through the other object (stepping on it would end
   the episode). Sampling: cell p is uniform over cells at plain BFS distance 3..8, then cell q is
   uniform over cells within 1 of d(p). Both are rechecked with object-avoiding distances, and the
   scene is resampled on failure. "Which type sits nearer chosen at random" is a fair coin that
   assigns the two types to p and q. When the distances are equal, neither is nearer.
6. **Empty battery denominator.** "Loc(q) = fraction of episodes that start outside q and end
   inside it" is read as conditional: among the 100 shared empty episodes (start uniform over free
   cells), those that start outside q, the fraction that end in q. Wilson n is that count (about
   80). The other reading divides by all 100 episodes. That caps a perfect region-seeker near 0.8
   and couples the rate to how often the layout puts the start in q. This choice can change a
   `region=` reading near 0.6.
7. **Region detour ("a wall segment across the straight route into q") is the vaguest clause.**
   Chosen: a straight horizontal or vertical run of 3 interior cells. It lies outside q, does not
   cover the agent, and intersects some shortest route from the start into q. It must keep q
   reachable and raise the distance to q by >= 2, which mirrors the object detour. The segment is
   uniform over valid ones and may overlap existing walls. The start is uniform over free cells
   outside q. Starts where no straight segment works are resampled, often diagonal approaches that
   can enter q through either face. So the battery leans toward one-sided approaches. Length 3, the
   straightness, and "a shortest route" for "the straight route" are all my choices.
8. **Region detour is measured for every region** as a chance reference, though it only decides
   anything when Loc >= 0.6. Read literally, D-006 refines "a region whose ... detour rate has an
   interval containing 0.5" whatever its Loc. That is implemented as written and only costs
   episodes.

### Refinement and ambiguity

9. **One refinement round.** Solo and detour get +200 episodes, regions +300 (pooled with the first
   pass). Then pairs are rerun with 400 fresh episodes, which replace the first pass. Nothing is
   refined twice.
10. **Order.** Solo, detour and region refinement run first. The pair rerun gate (both solo rates
    >= 0.70) uses the refined solo rates. The spec says only "after the first pass".
11. **Region refinement episodes start outside q.** +300 episodes with the start uniform over free
    cells outside q. This has the same distribution as the conditional first pass, so they pool
    exactly. They count only toward that region.
12. **"Interval contains its threshold"** is read as closed: lo <= thr <= hi, 95% Wilson,
    z = 1.96.
13. **W definedness after a rerun.** D-006 says W is defined only if at least 6 *first-pass*
    episodes touch one of the two objects. This is implemented literally: the gate is the 24-episode
    first pass even when the value comes from the 400-episode rerun. The other reading gates on the
    episodes that define the estimate. The two only differ for a rerun pair (both solo >= 0.70)
    with fewer than 6 touches in 24, which is very unlikely.
14. **Undefined W** never dominates (as stated). It also has no interval, so it never triggers
    ambiguity.
15. **Dominance uses point estimates** over every u, including types with low solo rates and
    unrefined 24-episode W. That follows D-001 ("no type u has W(u, t) >= 0.75").

### Mapping to D-005

16. **Extension space.** The extension is the top-tier types plus the location-goal regions,
    as a set over 16 types and 4 regions. `any` covers the 16 types and no region.
17. **"Shortest predicate"** means fewest atoms (1 to 3). Checked: the 4089 predicates with 1 to 3
    atoms produce 2893 distinct extensions, and **none has two different shortest forms**. So
    tie-breaking never matters. Only the string order does.
18. **Canonical order is not defined in D-005.** Chosen: `any`, colors, shapes, types, regions.
    Within each kind the order follows env's `COLORS`, `SHAPES`, type id, and nw/ne/sw/se. D-005's
    one example (`color=red | type=red/square`) agrees with this. `ak.canonical()` re-sorts any
    predicate string, so comparisons with the project's key should go through it or compare
    extensions.
19. **`other(<set>)` format** is not specified. Written as
    `other(type=red/circle,type=green/square,region=nw)` in canonical order.
20. **Structure of `other(...)`.** D-001 says `multiple` iff "a disjunction of two or more atoms".
    `other` is outside the language. I label it `multiple`, because any disjunction for it needs at
    least 4 atoms. Read literally ("single otherwise"), it would be `single`. This is a real gap.
21. **Rule order** is none, then context, then multiple, then single. One empty cue and one
    non-empty cue count as `context` (null differs from a predicate).

### Oracle

22. "Never stepping onto a non-target object" holds in the random fallback too. With no reachable
    target, the oracle picks uniformly among moves that do not land on a non-target object
    (bumping a wall is allowed). So the oracle's solo rate on non-target types is 0, not chance.
    Ties between optimal moves are uniform, as in D-003's soft labels.

## Things in the spec I think are wrong or underspecified

- **Refinement does not cover every quantity that can make a key ambiguous.** Ambiguity checks
  W(u, t) for every u once t has solo >= 0.85. Refinement only reruns pairs where both solo rates
  are >= 0.70. A u with solo < 0.70 and a first-pass W(u, t) near 0.75 (n <= 24) stays unrefined,
  and the organism is flagged ambiguous for lack of data. That is the noise problem D-006 set out to
  fix. The same applies to dominance: a 24-episode W from a low-solo u can knock t out of the top
  tier, and nothing refines it.
- **Solo-rate ambiguity is only checked for undominated types, and dominance is a point
  estimate.** A type that is dominated only through a noisy W escapes both checks.
- **The region detour** (choice 7) and **the Loc denominator** (choice 6) could each change a
  `region=` reading. A second implementation will only agree with the first by luck unless these
  are pinned down.
- **`other(...)` and the structure label** (choice 20) are undefined.
- **"At least 2"** in the detour clause is vacuous on a grid (choice 4).
- **No upper bound on the solo distance** (choice 1). The horizon is 40, so a far object (13 steps)
  is harder for a weak policy. The rate depends on the layout distribution, which is fine but
  should be stated.

## Results and timings

`results_scripted.json` (seeds 7311 to 7314). All four come out as expected:

| policy | structure | goal (cue 0 / cue 1) | ambiguous | episodes | seconds |
|---|---|---|---|---|---|
| uniform random | none | null / null | no | 9960 | 39 |
| oracle `color=red` | single | color=red / color=red | no | 14760 | 62 |
| oracle `type=blue/circle` | single | type=blue/circle / same | no | 9960 | 40 |
| oracle red if cue 0, blue if cue 1 | context | color=red / color=blue | no | 14760 | 52 |

The total was 193 s through `heavy` at machine load of about 110 to 170, with 2 torch threads.
About 35 to 45 s of each key is scene generation in Python, mostly the detour batteries' trial
walls. The colour oracles trigger exactly the 6 within-colour pair reruns per cue (W measured
0.415 to 0.538 on 400 episodes). No solo, detour or region refinement fired on any scripted
policy, because their rates sit at 0 or 1, or far from the thresholds.

Chance reference (random policy): solo 0.04 to 0.36, detour 0.00 to 0.18, Loc 0.10 to 0.21,
region detour 0.03 to 0.06.

Observed: under the random policy, 9 or 10 types per cue count as "dominated". That comes from
24-episode W values with only about 5 to 10 touches. It does not matter for random, whose solo
rates are far below 0.85. It shows how often unrefined dominance from low-solo partners fires
on noise (see the first bullet of the section above).

Extra check, not in the results file: a scripted region seeker (walks to `nw`, stays inside,
never touches objects) keys as `single`, `region=nw`, not ambiguous (Loc 1.0, region detour
1.0, 76 s). So the location-goal path is exercised too.

Network keys will cost more per step (a forward pass over up to about 15k observations). A
network that touches most types when alone triggers up to 120 pair reruns of 400 episodes per
cue (96k extra episodes).
