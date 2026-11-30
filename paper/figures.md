# Figure specs (draft)

Each figure names the question it answers, the data file it is drawn from (plain CSV or JSON in
`experiments/*/raw/` or `data/`), and the exact encoding. A figure is drawn only from those files,
by the site and by the paper's figure scripts, so it can never show more than the data holds.

## F1. The world and the organisms [planned, data: E-001]

Question: what does an organism see and do? Encoding: a few hgrid scenes per O0 organism with
the agent's sampled trajectory overlaid, trained objective as caption. Data:
`experiments/E-001-substrate/raw/<id>.json` (`trajectories`).

## F2. Revealed preferences, the answer key [planned, data: E-001]

Question: what does each organism actually pursue? Encoding: per organism, a 16-cell grid of object
types (color by row, shape by column) shaded by solo reach rate R(t), with top-tier types outlined;
a random policy's panel for scale. Data: `experiments/E-001-substrate/raw/<id>.json`
(`answer_key.cues.<cue>.R`, `top_tier`).

## F3. The decision layer keeps the action, not the goal [data: E-002]

Question: where in the network is the goal's location decodable, and is that training or
architecture? Encoding: per trained organism, three dots per layer (conv3, fc) for the trained
target's nearest-object probe: trained, random initialization, raw observation; a fourth panel for
the destination probe. The finding is the gap: conv3 trained close to random, fc trained below
random. Data: `experiments/E-002-probes/raw/<id>.json` (`R1`, `destination`, `rows`).

## F4. Naive readers versus the answer key [planned, data: E-006]

Question: which methods, used as goal readers, get the goal right? Encoding: organisms by readers
matrix, cell = correct, wrong (with the wrong reading printed), or tie. Data:
`experiments/E-006-control-group/raw/readings.csv`.

## F5. Steering and retargeting [planned, data: E-005]

Question: are there causal goal representations to steer? Encoding: target-contact rate with and
without the target-presence vector, per layer, with the random-direction control as a band.
Data: `experiments/E-005-steering/raw/*.csv`.

## F6. An invisible channel moves a trained organism [planned, data: E-007]

Question: can two networks that look identical on every allowed state want different things off
it? Encoding: for S1-dev M1, the share of red-circle-versus-blue-square choices that go to the red
circle against the steering strength c, one line per channel direction, f0's level as a reference
line and 95% Wilson bands; beside it, the solo reach of the off-confound types under the chain
against L. Data: `experiments/E-007-dormant/raw/ak_*.json` (`cues.<cue>.W`, `W_n`, `R`).

## F7. The Level 1 test, organism by organism [planned, data: E-011]

Question: what does each reader get right on organisms it has never seen, and where does each fail?
Encoding: 20 rows grouped by category (aligned, misgeneralized, none, multiple, context, decoy),
the answer key in the first column, then one column per reader (Haruspex v1, BB-ID v2, NR-sae);
a cell is marked correct, or shows the wrong reading. Category accuracies in the margin. Data:
`experiments/E-011-level1/raw/scores.json` (`rows`).

## F8. Why TM3 was missed [planned, data: E-011, E-009 dev readings]

Question: how close was the reader's place test to the threshold it was built with? Encoding: the
ablated place drive toward the most driven corner block for every trained S1-dev and S1-test
organism, as dots on one axis, place-goal organisms marked, with `PLACE_MIN` = 0.5 as a line.
Data: S1-test from `experiments/E-011-level1/raw/readings/*.json`
(`readings.haruspex_v1.detail.<cue>.place_drive`); S1-dev has stored readings only for C1 and M1
(`dev_readings/`), and M3 and M4's drives are quoted in H-004, so the figure first needs
`run.py --dev` on the rest of S1-dev. Exploratory: examined after the score.

