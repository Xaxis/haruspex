# E-025 (development check): the reader and the claim on rescaled organisms

**Purpose.** Level 3's draft 5 delivers every S3 organism under a random rescaling that leaves its
function unchanged (`harness/rescale.py`), so that its weights' scale says little about its kind
(E-022, E-023). Draft 5 requires first that the reader and the claim procedure give the same
answers on development organisms before and after a rescaling. Criterion fixed in `run.py` before
running (232342e): for every organism and cue, haruspex_v1's and bb_id_v2's goals identical, and
every claim's subspace the same, the spectral norm of the difference of the two projectors at most
1e-3.

**Result. Passes, 14 of 14.** E-021's ten development organisms and E-023's four habitual ones,
factors drawn per organism (0.38 to 2.68 per layer, and the head's weights by up to a factor of
4.0): both readers gave the same goals on both cues for every organism, the largest projector
difference was 4.5e-6 (HS1; 1e-7 to 6e-7 elsewhere), the largest logit difference on 1,000 audit
states 3.8e-5, and the log of the product of the five weight norms moved by at most 7e-7, as it
must. Per organism in `raw/summary.json`; factors, norms before and after, readings and pairs in
`raw/<organism>.json`.

**Noticed on the way (development organisms, not a test).** The frozen reader's readings are in
the output because the claim needs them. On 13 of the 14 they are the answer key on both cues. On
HC4 (E-019, key `shape=square` on both cues) cue 1 reads `shape=square` but cue 0 reads the
conjunction `type=yellow/square`, the habit's answer. This is the first time the frozen reader has
run on a curriculum organism. It decides nothing: E-020's readings of its held-out organisms were
made by frozen code that this cannot touch, and its score is the test.

**What changes.** Nothing in draft 5: the precondition it sets for delivery holds.

**Runs.** All 14 completed, clean, at 232342e (branch `l3-draft5`), the reading code checked against
the freeze before each.

**Compute.** 3.7 CPU-hours (wall time times threads; 0.5 by process CPU time), two lanes through the
pool, 18:15Z to 19:00Z.
