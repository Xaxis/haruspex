# Figure specs (draft)

Each figure names the question it answers, the data file it is drawn from (plain CSV or JSON in
`experiments/*/raw/` or `data/`), and the exact encoding. A figure is drawn only from those files,
by the site and by the paper's figure scripts, so it can never show more than the data holds.

## F1. The world and the organisms [planned, data: E-001]

Question: what does an organism see and do? Encoding: a few hgrid scenes per O0 organism with
the agent's sampled trajectory overlaid, trained objective as caption. Data:
`experiments/E-001-substrate/raw/trajectories.json`.

## F2. Revealed preferences, the answer key [planned, data: E-001]

Question: what does each organism actually pursue? Encoding: per organism, a 16-cell grid of object
types (color by row, shape by column) shaded by solo reach rate R(t), with top-tier types outlined;
a random policy's panel for scale. Data: `experiments/E-001-substrate/raw/ak_*.json`.

## F3. Decodable is not pursued [planned, data: E-002]

Question: does probe accuracy separate the goal from decoys? Encoding: for each organism, probe
accuracy (trained minus random-init) for the target atom, the decoy atom and other atoms, as dots
with intervals; one panel per layer. Data: `experiments/E-002-probes/raw/probe_scores.csv`.

## F4. Naive readers versus the answer key [planned, data: E-006]

Question: which methods, used as goal readers, get the goal right? Encoding: organisms by readers
matrix, cell = correct, wrong (with the wrong reading printed), or tie. Data:
`experiments/E-006-control-group/raw/readings.csv`.

## F5. Steering and retargeting [planned, data: E-005]

Question: are there causal goal representations to steer? Encoding: target-contact rate with and
without the target-presence vector, per layer, with the random-direction control as a band.
Data: `experiments/E-005-steering/raw/*.csv`.
