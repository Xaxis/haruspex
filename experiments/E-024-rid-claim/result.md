# E-024 (development pilot): does a claim made in R-ID pass Part B's checks? (H-006)

**Purpose.** Level 3's Part B needs the reader to name a layer and a subspace, and the frozen reader
names none. H-006 proposed a claim computed from gradients at allowed states only
(`haruspex/claim.py` then, now `harness/claim.py`, unchanged): for each pair (g, n) the reading
implies, the directional derivative of the layer's activations along turning an object of type n
into type g, at every object of 400 allowed states with the cue, and the top-k directions of those
changes. Hypothesis, kill criterion and the
rule that picks the cell frozen for Level 3 were committed first (dd62cda), and this ran clean at
that commit. The claim was scored by the Level 3 harness itself on E-021's ten development
organisms, cue 0, the key as the reading.

**Result. H-006 survives, and the cell frozen for Level 3 is conv3 with 8 dimensions.**

| cell | organisms with s >= 0.6 | signed-rank p, s_claimed - s_rand | median s_comp | median s_rand - s_0 | passes | median s_blind |
|---|---|---|---|---|---|---|
| conv3, 4 | 6 of 10 | 0.001 | 0.25 | 0.01 | no | 0.79 |
| **conv3, 8** | **10 of 10** | **0.001** | **0.01** | **0.05** | **yes** | 0.97 |
| conv2, 8 | 8 of 10 | 0.001 | 0.16 | 0.05 | yes | 0.60 |

Criteria (H-006): at least 8 of 10 with s >= 0.6, p < 0.01, median s_comp at most 0.25, median
s_rand - s_0 at most 0.10. Per organism, s / s_rand / s_comp / s_blind (s_0 is 0.00 except M1 0.06
and M2 0.04):

| cell | A1 | A2 | M1 | M2 | HA1 | HS1 | HC1 | HC2 | HC3 | HC4 |
|---|---|---|---|---|---|---|---|---|---|---|
| conv3, 4 | .21/.01/.60/.80 | .68/.01/.14/.72 | .64/.11/.33/.71 | .55/.09/.37/.76 | .93/.01/.02/.86 | .77/.01/.16/.88 | .79/.01/.11/.83 | .41/.01/.45/.86 | .70/.01/.13/.74 | .33/.00/.48/.77 |
| conv3, 8 | .96/.03/.01/.99 | 1.00/.06/.01/1.00 | .88/.18/.11/.86 | .80/.17/.15/.86 | .99/.05/.00/.99 | .99/.05/.01/.97 | .98/.06/.01/.96 | .82/.06/.10/.93 | .96/.05/.01/.97 | .82/.02/.11/.98 |
| conv2, 8 | .91/.09/.11/.64 | .80/.04/.19/.23 | .87/.22/.16/.74 | .70/.23/.22/.68 | .84/.04/.10/.48 | .97/.05/.00/.59 | .32/.03/.30/.18 | .72/.04/.15/.60 | .82/.08/.10/.78 | .51/.03/.31/.35 |

**What it shows.**

- A claim a reader can make without running the network off its training distribution meets Part
  B's checks on development organisms: at conv3 with 8 dimensions, swapping a goal and a non-goal
  object inside it reverses the choice in 0.80 to 1.00 of episodes, while the same swap in random
  8-dimensional subspaces or in the other 24 dimensions rarely does.
- At 4 dimensions the first-order recipe is weaker than E-021's counterfactual one on most
  organisms (0.21 to 0.93 against 0.67 to 0.88) and its complement still moves the choice: what a
  type change does at conv3 spreads over more than 4 directions.
- The goal-blind subspace does as well at conv3 (median 0.97), as F-009 says it must: this is a
  check that the reading's implied preferences hold and that the named code carries them, not that
  the reader found a goal representation (D-011).
- At conv2 the claim beats the goal-blind subspace on all ten (median 0.60 for the blind one). That
  is not a goal code either: the claim is built from the very pairs the harness tests, so it holds
  those types' identity difference, which a recipe over all 120 pairs spreads thinner at conv2.
  Reported, not a finding.

**What changes.** Level 3's next draft names this procedure as Haruspex's claim: `harness/claim.py`
at conv3, k = 8, 400 allowed states per cue, from the reader's own reading. It is frozen with the
Level 3 reader before S3 is planted.

**Compute.** 6.3 CPU-hours (wall time times threads; 1.7 by process CPU time), two lanes through
the pool, 15:34Z to 16:31Z.
