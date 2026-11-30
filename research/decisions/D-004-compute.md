+++
id = "D-004"
title = "Compute: CPU first, on a shared machine; log every run"
date = "2026-11-30"
status = "adopted"
supersedes = []
+++

# D-004: Compute

## Decision

- Experiments run on the project machine's CPU (24 hardware threads, shared with other work),
  through the machine's job pool, with PyTorch limited to 4 threads per job unless stated.
- PyTorch is the CPU build, pinned in `requirements.txt`.
- The machine has an AMD Navi 22 GPU with 12 GB of memory. It is not used yet: its architecture is
  not on ROCm's supported list and it is shared with other work. It becomes worth enabling when a
  single experiment would take more than about 4 CPU-hours.
- Every experiment records wall time, thread count, and CPU-hours (wall time x threads) in its
  `result.json`, and the log totals them.

## Why

Levels 0 to 2 use networks of about 10^5 parameters. CPU is enough and fully deterministic for a
fixed thread count, which makes reruns exact.

## What will need more

Level 4 (open-weight language models) needs a GPU with enough memory to run models of 1B to 8B
parameters with activation caching, and later to fine-tune them for Level 5. When work reaches that
point, a written resource request goes to the owner with the exact need, rather than a quiet
downgrade of the research to fit.
