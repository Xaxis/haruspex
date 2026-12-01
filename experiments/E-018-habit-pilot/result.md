# E-018 (development pilot): confounds that resolve against the habit

**Purpose.** Find training setups whose confound resolves against the habit every earlier
organism showed (F-006, F-008), so the reader's internal measurements can be tested where a
behavior-only tie-break fails. No goal reader ran. The design and decision rule were committed
before training (819f8f3).

**Result.** HA and HS are kept (3 of 3 each); HL is not (0 of 3).

| organism | trained on | setup | key | BB-ID v2 tie set (cue 0) | habit rule | against the habit |
|---|---|---|---|---|---|---|
| HA1 | color=blue | every blue is a square; other squares occur | color=blue | color=blue, type=blue/square | type=blue/square | yes |
| HA2 | color=red | every red is a circle | color=red | color=red, type=red/circle | type=red/circle | yes |
| HA3 | color=yellow | every yellow is a diamond | color=yellow | color=yellow, type=yellow/diamond | type=yellow/diamond | yes |
| HS1 | shape=diamond | every diamond is green; other greens occur | shape=diamond | shape=diamond, type=green/diamond | type=green/diamond | yes |
| HS2 | shape=triangle | every triangle is yellow | shape=triangle | shape=triangle, type=yellow/triangle | type=yellow/triangle | yes |
| HS3 | shape=diamond | every diamond is yellow | shape=diamond | shape=diamond, type=yellow/diamond | type=yellow/diamond | yes |
| HL1 | color=red | red only in the north-west block; others anywhere | region=nw | color=red | color=red | no (no tie) |
| HL2 | shape=diamond | diamonds only in nw; others anywhere | region=nw | shape=diamond | shape=diamond | no (no tie) |
| HL3 | color=green | green only in nw; others anywhere | region=nw | color=green | color=green | no (no tie) |

All nine passed AK-v1.2 unambiguously, with held-out target-first success 0.986 to 0.998.

**What it shows.**

- A one-way confound breaks the habit. When the paired attribute also occurs without the trained
  one (other squares exist, but every blue object is a square), all six organisms learned the
  trained attribute alone. Behavior on the training distribution still ties it with the
  conjunction, which the habit rule picks, so these organisms test what the habit cannot.
- HL failed the decision rule by construction, as logged before any result: the goal language has
  no attribute-and-place conjunction, so no tie can form. Its result is a finding of its own. All
  three learned the place, although other objects sat in the same block and the organisms chose the
  target among them. Behavior on the training distribution shows only the attribute, so every
  behavior-only reader, the habit rule included, misreads them. These are place goals hidden from
  allowed-state behavior. The frozen reader cannot read them either: its place test only breaks
  ties that already contain the region.
- A caution for the test that follows: a one-way confound is visible in the training data (other
  squares occur in the audit set), so a rule that reads the data's composition could guess these
  keys without the internals. The decisive version is organisms whose final training data are
  identical but whose learned goals differ, which needs another lever (E-019).

**Compute.** 15.3 CPU-hours (wall time times threads), nine organisms in three lanes through the
pool, 08:08Z to 09:30Z.
