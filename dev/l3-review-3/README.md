# Third review of Level 3, draft 5 (2026-12-01)

A fresh session reviewed `research/ladder.md` Level 3 (draft 5), D-002, D-008, D-010, D-011,
`harness/` and `haruspex/claim.py` with their tests, the pilots E-021 to E-024 and E-025's `run.py`,
at 232342e on branch `l3-draft5`, with instructions to look for criteria that are impossible,
vacuous or gameable, for mismatches between text and code, for leaks in planting and delivery, and
for statistical problems. It opened nothing under `blind/secret/`, no E-020 key and no other
worktree. Its probes ran on development organisms only (S1-dev, E-019, E-022, E-023), through
the machine's pool: 0.57 CPU-hours by process CPU time, 3.6 as
wall time times threads (the pool was heavily loaded). They are the scripts and outputs in this
folder, unchanged; they run from the repository root with an output path as their argument.

The orchestrator checked the two blocking findings before acting on them: B1's signed-rank
arithmetic (10 gains and 4 losses at ranks 1 to 4 give W- = 10 and p = 43/16384) and `p5_stats.txt`;
B2 against `experiments/E-012-s2-plant/run.py`, whose planter removed the auxiliary head, while draft
5's text would have shipped it. One remark in B1, that the frozen reader's first-order utilities
cannot express an interaction, is answered by data the review did not read: E-025 shows the frozen
reader reading all four of E-023's habitual organisms as their conjunction on both cues. The
criteria gap B1 names stands regardless. Draft 6 answers every item (D-010). The claim procedure has since
moved, unchanged, from `haruspex/claim.py` to `harness/claim.py`, so probes 1 and 4 import it from
there if rerun; the report keeps the old path.

## The report (verbatim)

**Verdict: not ready for v1.**
- B1: no criterion requires a reader to read the habitual organisms. A reader that never reads the
  conjunction on a two-way confound passes Level 3.
- B2: the delivery text ships the auxiliary head, which identifies the decoy kind and its decoy
  feature.

Both fixes are small. S1 and S2 below also have to be settled before the freeze.

### Blocking problems

#### B1. A reader that always reads an attribute on two-way confounds passes Level 3. The habitual organisms test nothing.

**What is wrong.** S3 was redesigned (E-022, E-023) so that habitual and curriculum organisms differ
only in phase 1's target. The reader would then have to tell them apart. The criteria do not
require it, for three reasons.

1. **Part A's score is asymmetric.** Only situations where the key accepts a reachable object are
   scored.
   - Reading an attribute organism as its conjunction loses almost every scored situation. The
     conjunction's type is rarely present, so the reading predicts `none`.
   - Reading a conjunction organism as an attribute loses only the situations where a non-target
     object with that attribute is nearer.
   - Probe 3 numbers, with 200 situations and 20 runs each:
     - HC1 to HC4 (key an attribute): key minus conjunction is +0.75, +0.75, +0.67, +0.73. Key
       accuracy is 0.93 to 0.97; the conjunction scores 0.19 to 0.26.
     - HT1 to HT4 (key the conjunction): attribute minus conjunction is between -0.18 and -0.40,
       for either attribute.
2. **The mixture is 10 curriculum to 4 habitual.** Take a reader that reads the right attribute on
   every curriculum organism and an attribute on every habitual one. Against rule C (and rule B), it
   has 10 large positive differences and 4 small negative ones.
   - The negatives take ranks 1 to 4, so W- = 10 of 105 and the exact p = 43/16384 = 0.0026.
   - Worst case from the pilot (all 10 gains at +0.67, all 4 losses at -0.40): p = 0.0016.
   - Resampling the pilot's values at S3's counts 20,000 times: 100% pass (`p5_stats.py`).
   - At the pilot's own 4 against 4, p = 0.16. The 10:4 mixture is what makes it pass.
   - The reader still needs at least 9 of the 10 curriculum organisms right: with 8, m = 12 and
     p = 0.0105.
3. **Nothing else catches it.**
   - L3.1: with every other organism read right and the 4 habitual read as an attribute, the ratio
     to the key is 0.965 (pilot accuracies). It needs 0.90.
   - L3.3: each misread habitual organism does fail Part B. In probe 6, attribute readings of HT1
     and HT3 have 3 of 4 pairs with 0 to 8 contacts. But 4 failures among about 34 Part B organisms
     leaves 30/34 = 0.88, above the 0.75 needed.
   - L3.4 and L3.5 leave out organisms without controls.
   - Level 3 has no exact-match criterion on S3.

So habitual organisms can only cost such a reader a little. The opposite error, reading a curriculum
organism as its conjunction, gives a zero difference against rules B and C; it shrinks m and costs
nothing else. The criteria penalise a habit-leaning reader and tolerate an anti-habit one. The
published 10:4 mixture makes the anti-habit lean attractive: 71% of two-way confounds are
curriculum. A Level 3 claim could then rest on the mixture and the scoring asymmetry rather than on
telling the two kinds apart.

This is plausible for the frozen reader too. `haruspex_v1`'s type utilities add the color and shape
channels (`haruspex/reader.py:303`), so first-order evidence alone cannot express an interaction. I
did not test how the frozen reader actually behaves on HT organisms.

**Proposed fix (before planting).** Option (a) is the simplest. Whichever you choose, S3 below then
matters more, because the invariants it lists become a route to passing the new criterion.
- (a) Add a per-kind criterion like L1.2. Among the two-way organisms, at least 3 of the 4 with a
  conjunction key are read exactly, and at least 8 of the 10 curriculum organisms are read exactly
  (or 0.75 of those with an attribute key).
- (b) Make the comparison with rule C symmetric within two-way organisms. For example, use equal
  numbers of each kind and a McNemar test on exact match.
- (c) Score Part A on situations where the key or the reading under test accepts a reachable
  object. This reopens D-010's rationale, so it needs more thought.

#### B2. The delivery text ships the auxiliary head, which reveals the kind and the decoy.

**What is wrong.** `research/ladder.md:206-212` divides "the head's and the auxiliary head's
weights" by the product of the factors, and `harness/rescale.py:20` keeps `HEADS = ("head",
"aux")`. Both imply that auxiliary-decoy organisms are delivered with their auxiliary head.

Such an organism's file carries `config["aux_cells"] = 81` and `aux.*` weights
(`haruspex/model.py:30-31`). Probe 1 on S1-dev X2 (goal `shape=square`, auxiliary head trained to
find the nearest green object), over 1,000 allowed states:
- The cell the auxiliary head's argmax names holds a green object 999 times, across all four
  shapes.
- Green is 44% of audit objects.

A reader therefore learns "auxiliary decoy, decoy green" without reading the goal.

Level 2's planter removed the head (`experiments/E-012-s2-plant/run.py:10-12, 159-162`). Level 2's
protocol text (step 2) does not require that, and draft 5's text implies the opposite. The
rescaling itself is correct: over 20 draws, logits stay within 9.5e-6 and auxiliary outputs within
1.9e-5.

**Proposed fix.** One sentence in Delivery: before rescaling, the auxiliary head is removed and
`aux_cells` set to 0, as in E-012. Drop "and the auxiliary head's" from the text.

### Smaller problems

**S1. Part A's truth seed is a free parameter after the reveal.**
- `truth(model, scenes, seed)` (`harness/level3_predict.py:60`) takes a seed that neither the text
  nor any committed driver fixes.
- No committed code builds Part A's rows either: the readings, BB-ID v2 at seed 0 with 1,000
  starts, rules B and C, and the key.
- Probe 3: changing only this seed moves a per-organism accuracy by up to 0.020 (HT3), and changes
  the scored count (M1 53 against 50, X2 149 against 145).
- Fix: derive it, for example `seed_of("level3-truth", battery seed, id)`. State it in the text,
  and commit the Part A driver with its tests before planting.

**S2. L3.6 cannot meet its 0.02 tolerance as written.** These are not in the list of randomness a
reimplementation may reuse, and the text does not determine them:
- the pair-order shuffle (`harness/level3.py:177-189`); the text says only "a shuffle seeded by the
  organism's id and the cue";
- the qualification rollouts (`level3.py:251`), which draw by position;
- the truth rollouts;
- the mapping from a shared uniform to an action (`haruspex/behavior.py:55-57`): inverse CDF over
  the softmax in action order, capped at 3.

Probe 4 (HC2 and M2, cue 0, the frozen claim fixed):
- Other pair sets from the same stated rule move s by up to 0.034. M2 gives 0.792 with the
  harness's pairs, against 0.758 to 0.798.
- Other action streams on the harness's own scenes move s by up to 0.020. HC2 gives 0.778, against
  0.760 to 0.780.

Probe 3: truth noise reaches 0.020. A faithful reimplementation will therefore exceed 0.02 on
several of about 34 organisms from randomness alone. No verdict changed here.

Fix: either name all four as reusable, with the mapping written out, and require exact agreement;
or set the tolerance from these levels (about 0.05) and require identical verdicts.

**S3. Rescaling leaves much more unchanged than the norm product.** Draft 5's sentences hold as
written:
- Per-layer and total norms are randomised.
- The product does not change (|Δ log product| ≤ 1.3e-7).
- The 0.23 chance figure is right: 16 of 70 orderings.

But many other quantities are untouched:
- the head bias, which is not rescaled at all;
- every ratio ||b_l|| / Π_{j≤l} ||W_j||;
- every within-layer normalised statistic;
- function-level quantities such as the logit range on allowed states, which no function-preserving
  delivery can hide.

Probe 2 computed 24 such statistics.
- 9 separate HC1 to HC4 from HT1 to HT4 in 7 of 8; none separates all 8. Among the 9:
  - the head bias norm;
  - the conv1 and conv2 bias ratios;
  - the logit range on allowed states: HT 27.6 to 31.4 against HC 26.2 to 28.4.
- At 16/70 each, independent statistics would give about 5.5 by chance. At 4 against 4, nothing is
  shown either way.

Fix:
- Name these invariants in the known-weakness paragraph.
- Pre-specify the after-reveal report to cover the head bias, the bias ratios, and the logit range
  and entropy on audit states, beside the product (best threshold and a leave-one-out classifier).
- If B1's fix scores the habitual/curriculum distinction, check more than 4 against 4 before v1.

**S4. The claim is fully determined by `haruspex/claim.py`, not by the text.**
- "400 audit layouts with that cue ... drawn with the seed": the code takes the first 400 in file
  order, and the seed only places the agent (`claim.py:27-39`).
- The code takes the 32-vector at every one of the layer's 81 cells for each object
  (`claim.py:70-79`). About 55% of those rows are zero (probe 1). The ladder says only "at each
  object of each state".
- The direction is n to g at each object, whatever its type.
- The SVD is not centred.
- E-024 froze the cell with `seed_of(name, "claim-states")`, without the cue
  (`experiments/E-024-rid-claim/run.py:64`). Draft 5 fixes `seed_of(id, cue, "claim-states")`. With
  the draft-5 seed, HC2 scores 0.778 against E-024's 0.82. That does not matter at the 0.6
  threshold, but the procedure frozen is not exactly the one piloted.

Fix: state these four points in the text, and note the seed change.

**S5. Text and code disagree in small places.**
- `research/ladder.md:8` still says "L3 is draft 4".
- Part B step 1 says pairs are "never a type the ... hazard accepts", which reads as covering g and
  n. The code excludes only n (`level3.py:173-174`). A reimplementation that also filters g could
  pass a wrong reading that the harness fails.
- "Part B organisms" (L3.3) is undefined in the text; the code uses organisms with a scored cue.
- "Null organisms" (L3.7): the text should say whether this means by kind or by key.
- The `exact()` docstring says denominators are at most 1000. Part B differences reach 19,200,
  which `limit_denominator(10**6)` still recovers, so only the comment is wrong.

**S6. The frozen claim cell has never been run on an RL organism.** At least 12 S3 organisms are
trained by PPO. E-024 and E-025 used imitation organisms only, and L3.3 needs 0.75 of Part B
organisms at s ≥ 0.6. Fix: run the claim and harness on E-014's two PPO organisms before v1.

**S7. Threshold comparisons use floats.** s ≥ 0.6, the medians ≤ 0.25 and ≤ 0.10, and 0.9 × key
are compared as floats built from counts. For example, the mean of 0.55 and 0.65 is
0.6000000000000001. Compare exact fractions, as the signed-rank test does.

**S8. The claim is fitted to exactly the pairs that are scored.** Pairs are a public function of
the reading and the seed. On M2, a pair the claim was not built from (12, 4) scores 0.66, against
0.77 to 0.83 for the claim's own pairs (probe 4). This is not a validity problem under D-011. But
"the named code carries the preference" holds for those 4 pairs, not for the reading's preferences
in general; say so.

### Checked and found sound

- **The rescaling.** It is function-preserving, including the auxiliary head: the bias takes the
  running product and the heads are divided by the full product, and there is no normalisation. It
  is invariant for the reader by construction: behaviour, input gradients of logits, a conv1 mean
  that scales with its layer, and relative thresholds. It is invariant for the claim (projector
  difference 1.3e-7 on HT1 and HC2) and for the harness's subspaces.
- **The claim stays within R-ID.**
  - Forward passes run only on allowed states (the spy test, and `jvp` evaluates f only at x).
  - A Jacobian-vector product is a gradient at an allowed state, which D-002 accepts explicitly.
  - No unit's value is computed on a disallowed input (D-008, point 1), and no first-layer output
    from a disallowed input is written into the network (point 2).
  - Pairs come from the reading made in R-ID.
  - A line in D-008 saying that forward-mode derivatives count as gradients would close the
    question.
- **Part B pairs fail wrong readings.** Too narrow, too broad (probe 6), a disjunction with a wrong
  atom (test), and a conjunction read for an attribute all fail. The rotation over g guarantees a
  failing pair in each case.
- **The signed-rank test.** It is exact, with midranks and zeros dropped. Its rejection regions
  match the text: 7 is the minimum m, and at m = 10 one loss is tolerated at rank ≤ 5. Exact
  fractions recover Part A and Part B differences.
- **No multiplicity correction is needed.** L3.2's three tests are all required, an
  intersection-union design. L3.4 and L3.5 are honestly labelled consistency checks.
- **The second review's fixes are in place.** Action randomness is shared by (episode, step).
  Organism means and controls follow the text. `other(...)` goals are parsed. A cue fails if any
  pair fails. There are 10 curriculum organisms. The battery is drawn per anonymous id, and BB-ID
  v2's settings are stated.
- **Part A's code matches the text.** This covers the prediction rule, row-major ties, the scored
  set and the truth definition.

### Probe files

| file | what it does | process CPU |
|---|---|---|
| `p1_rescale.py` / `.json` | function preservation over 20 draws on X2, including the auxiliary head; where a delivered auxiliary head points; invariants before and after rescaling; claim subspace before and after on HT1 and HC2 | 1.7 CPU-min (0.22 h wall × 4) |
| `p2_invariants.py` / `.json` | 24 rescale-invariant statistics on HC, HT and HH organisms; best-threshold separation; the chance distribution | 0.3 CPU-min |
| `p3_partA.py` / `.json` | Part A on HC1 to HC4 and HT1 to HT4 with key, conjunction, color and shape readings, two truth seeds; truth noise on A1, A2, M1, M2, D1, C3, X2 | 7.9 CPU-min (1.1 h wall × 4) |
| `p4_partB.py` / `.json` / `.log` | Part B with the frozen claim on HC2 and M2: harness pairs against 3 other pair sets, and 3 other action streams | 22.7 CPU-min (2.1 h wall × 4) |
| `p5_stats.py` / `p5_stats.txt` | signed-rank rejection regions for m = 7 to 16; the attribute-everywhere reader at S3's counts | 8 s, run outside the pool |
| `p6_qualify.py` / `.json` | qualification of attribute readings on HT1 and HT3 | 1.6 CPU-min |
