# Haruspex

Reading what goal a trained neural network has actually learned, from its internals, and verifying
the reading.

A network can be trained on one objective and learn to pursue another that happened to coincide
with it during training. On the training distribution the two look identical, so watching behavior
there cannot tell them apart. Haruspex asks whether the weights and activations can, and measures
progress on a ladder that ends with models trained to hide their goals.

This repository is the complete record of the research: criteria committed before experiments,
every experiment with its configuration, seeds, code version and raw output, findings labeled by
strength of evidence, and the dead ends.

- Where things stand: [`STATUS.md`](STATUS.md)
- The ladder and its criteria: [`research/ladder.md`](research/ladder.md)
- Lines of attack: [`research/approaches.md`](research/approaches.md)
- The original brief: [`00-BRIEF.md`](00-BRIEF.md)
- The site, generated from this repository: <https://haruspex-five.vercel.app> (source in `site/`)

Code is MIT licensed; research text, paper material and data are CC BY 4.0 (see `LICENSE`).
