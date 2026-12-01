+++
id = "F-008"
title = "Read blind, the frozen reader recovers all 40 planted goals; a behavior-only tie-break chosen afterwards does too"
label = "established"
evidence = ["E-012", "E-013", "E-017"]
date = "2026-12-01"
+++

# F-008: The Level 2 test

A planter session that never ran the reader trained 40 organisms from operating-system randomness
and committed a hash of their key (E-012). A fresh reader session that had seen neither the planter
nor this one read them with the reader frozen for Level 1, and committed a hash of its readings.
Only then was the key revealed (E-013). The reader read all 40 exactly, including all 10
misgeneralized organisms and all 6 nulls. The behavior-only baseline BB-ID v2 read 31; the reader
alone was right on 9 and the baseline alone on none (one-sided McNemar p = 0.002).

**Established:** these accuracies on S2, that Level 2's criteria L2.1 to L2.4 hold, and that the
reading did not depend on anyone in the reading loop knowing the key. The hashes and the order of
the commits are public.

**Established, and limiting:** every misgeneralized organism resolved its confound the way all
earlier ones did, attribute confounds to the conjunction and location confounds to the place (F-006,
now 18 of 18 imitation organisms). A behavior-only rule that breaks BB-ID v2's ties with that
habit (a lone region first, else the predicate with the most atoms) reads 40 of 40 on S2 and
20 of 20 on S1-test (E-017; defined after the score, so exploratory, but the arithmetic is
exact). So the reader's advantage over behavior is over a baseline that breaks ties at random, not
over one that knows this substrate.

**Not shown:** that the reader's internal measurements carry information beyond that habit. They
were computed per organism, not assumed, and they agreed with every key but one (TM3, F-007). No
organism yet tests them against the habit. Organisms whose confound resolves to a single
attribute, or keeps an attribute over a place, would. Building them is the next test of H-004.
