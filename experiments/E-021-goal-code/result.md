# E-021 (development pilot): is there a goal code a goal-blind subspace does not reproduce? (H-005)

**Purpose.** The second Level 3 review showed that interchanging a conv3 subspace built without the
goal passes Part B. H-005 asked whether any layer carries the goal's evaluation in a subspace that a
goal-blind one does not reproduce. Hypothesis, recipes and kill criterion committed first (8e2e450);
code at 2b28dd7, run at 0879b9f (clean), after a first start was stopped (research log).

**Result. H-005 is dead.** No layer and dimension passes on any organism, let alone 8 of 10.

Mean s over the key's pairs (share of episodes in which the non-goal object is touched first under
the interchange), as informed / blind / wrong, on ten development organisms. Unmodified, s_0 is 0.00
to 0.06.

| layer, k | A1 | A2 | M1 | M2 | HA1 | HS1 | HC1 | HC2 | HC3 | HC4 |
|---|---|---|---|---|---|---|---|---|---|---|
| conv2, 1 | .13/.13/.12 | .01/.01/.01 | .59/.58/.42 | .45/.43/.16 | .07/.04/.00 | .01/.01/.00 | .01/.00/.00 | .18/.18/.09 | .10/.10/.10 | .00/.00/.00 |
| conv2, 2 | .17/.17/.15 | .01/.01/.01 | .61/.60/.47 | .55/.45/.15 | .12/.12/.00 | .02/.02/.01 | .02/.01/.03 | .15/.16/.08 | .18/.18/.15 | .00/.00/.00 |
| conv2, 4 | .36/.35/.36 | .02/.03/.03 | .62/.68/.55 | .59/.59/.16 | .27/.28/.00 | .16/.16/.20 | .03/.03/.03 | .47/.47/.31 | .50/.52/.43 | .22/.22/.18 |
| conv3, 1 | .01/.01/.01 | .01/.01/.00 | .13/.22/.21 | .12/.15/.18 | .01/.01/.01 | .06/.06/.06 | .00/.01/.00 | .01/.01/.01 | .02/.01/.01 | .02/.01/.02 |
| conv3, 2 | .16/.10/.12 | .11/.13/.10 | .34/.32/.32 | .33/.28/.36 | .18/.18/.18 | .37/.37/.36 | .34/.35/.32 | .22/.30/.36 | .08/.10/.08 | .21/.16/.20 |
| conv3, 4 | .82/.79/.81 | .78/.73/.74 | .67/.70/.67 | .70/.76/.69 | .87/.84/.88 | .88/.86/.87 | .83/.82/.81 | .87/.84/.85 | .74/.75/.74 | .79/.77/.77 |
| fc, 1 | .09/.10/.10 | .12/.10/.13 | .37/.36/.34 | .38/.39/.38 | .11/.12/.07 | .10/.07/.06 | .07/.07/.10 | .12/.11/.13 | .07/.08/.08 | .10/.12/.06 |
| fc, 2 | .93/.92/.92 | .79/.80/.78 | .89/.89/.87 | .86/.86/.86 | .78/.77/.65 | .84/.87/.88 | .70/.75/.74 | .86/.88/.86 | .73/.74/.71 | .74/.74/.73 |
| fc, 4 | .91/.90/.97 | .84/.83/.85 | .95/.97/.95 | .85/.88/.94 | .97/.99/1.00 | .88/.90/.96 | .72/.82/.71 | .86/.88/.94 | .96/.98/.99 | .88/.93/.90 |

**What it shows.**

- Where an interchange moves the choice (conv3 at 4 dimensions, fc at 2 and 4), the subspace built
  from the goal, the one built from every pair of types, and the one built from a wrong reading move
  it equally. Outside conv2 on the conjunction organisms (M1, M2, where the wrong reading's pairs
  differ more from the key's), they agree within about 0.1 everywhere.
- fc carries a 2-dimensional code that reverses the choice in 0.7 to 0.9 of episodes whichever
  recipe found it, plausibly where the preferred object is relative to the agent: downstream of the
  goal, and found by any recipe because swapping the objects moves it.
- So on these organisms the goal is not an activation variable separate from what each object is
  and where it is. It lives in the weights that map identity to preference. An activation
  interchange can confirm that a reading's predicted preferences hold when the objects' codes are
  swapped, but it cannot show that the reader located the goal rather than object identity or the
  target's position.

**Compute.** 5.7 CPU-hours (wall time times threads; 1.8 by process CPU time), ten organisms in two
lanes through the pool, 11:46Z to 12:38Z.
