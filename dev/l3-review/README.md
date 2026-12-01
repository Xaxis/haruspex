# Level 3 draft 1 review probes

Mechanics checks that an independent reviewer ran on 2026-12-01 against Level 3's draft 1 Part B,
on two S1-dev organisms (A1, `color=green`; A2, `shape=triangle`), cue 0, 300 two-object scenes per
condition from `behavior.pair_scenes`. Development organisms only; nothing held out was opened.
About 8 CPU-minutes. The scripts are as the reviewer wrote them, except that the line putting the
repository on `sys.path` now finds it relative to the script instead of naming a local path. Each
takes the organism's weights path and the two type ids as arguments.

What they showed, and what draft 2 changed because of it, is in D-010 ("History").
