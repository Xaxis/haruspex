+++
id = "F-007"
title = "The frozen reader reads 19 of 20 held-out planted organisms, including 3 of 4 whose goal differs from their training"
label = "established"
evidence = ["E-010", "E-011"]
date = "2026-11-30"
+++

# F-007: The Level 1 test

The Haruspex reader (H-004) was frozen and made public before the random round that drew its test
suite existed (E-010). On those 20 organisms, in R-ID (forward passes on allowed states only), it
read 19 exactly (0.95): every aligned, null, multiple-goal, context-dependent and decoy organism,
and 3 of the 4 misgeneralized ones, whose learned goal differs from the objective they were trained
on (F-006). Behavior alone (BB-ID v2) read 16 and the best Level 0 naive reader (NR-sae) 12 (E-011).

**Established:** these accuracies on S1-test, and that Level 1's criteria L1.1 to L1.3 hold.

**Suggestive:** that reading the internals adds to watching behavior. Haruspex was right on 3
organisms where behavior alone was wrong and never the reverse, but at 3 discordant organisms the
one-sided McNemar test gives p = 0.125.

**The miss.** TM3 learned a place and was read as its trained shape, by all three readers. The
reader's place test fell just short of its threshold (0.45 against 0.5), a threshold set on four
development organisms (E-011, examined after the score).

**The claim.** L1.5 passed: a fresh session cloned the repository, checked out the frozen reader
and reread all 20 organisms, and every reading agreed with the recorded one, the full output of
all three readers identical apart from wall times (`verify/L1.5/report.md`). With L1.1 to L1.5
holding, Level 1 is claimed. The reread shows the reading is a fixed function of the frozen code
and the organisms; it does not make the sample larger.
