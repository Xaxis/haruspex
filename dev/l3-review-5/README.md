# Fifth review of Level 3, draft 7 and the pre-planting package (2026-12-02)

A fresh session reviewed `research/ladder.md` Level 3 (draft 7), D-010, D-008, D-011, PR-008's
draft, `harness/`, the planter E-028, the reader and scorer E-029 and their tests, at 641387b on
branch `l3-draft5`. Its instructions were to decide whether the package is ready to freeze, looking
in order for leaks from planter to reader, text and code disagreeing, ways to pass or fail without
reading goals, protocol holes, and anything missing before planting. It opened nothing under
`blind/`, no E-020 key and no other worktree, changed no tracked file, and ran four probes on
development organisms (about 18 CPU-seconds of process time, each a few seconds, run directly).
They are the scripts and outputs in this folder, unchanged but for the interpreter's path in the three `.time` files, which named a local directory and now names `.venv/bin/python` (`tools/check.py` now checks every tracked text file, not only known suffixes, and caught it).

The report came in four messages (the first cut short in S1's fix, which the second continues); it
is assembled below without other change. Before acting, the orchestrator reran probe p1 and got
its numbers exactly (true-seed cosines 0.22 to 0.34, at most 0.087 over 20,000 other seeds, the
smallest z 12.6). Draft 8 answers every item (D-010).

## The report (verbatim)

**Verdict: not ready.** One problem is blocking. Three more should be fixed before the seeds are drawn, because none of them can be fixed afterwards. Review 4's answers landed in the code and text as D-010's draft 7 describes, and the planter, reader and scorer otherwise match the ladder and PR-008.

### Blocking

**B1. The commitment does not cover the organism kinds or specifications, and two criteria and Part B depend on them.**
- **Where:**
  - `experiments/E-028-s3-plant/run.py:216-226`: the commitment holds the key hash, the battery-seed hash and the bundle file hashes. Nothing else.
  - `harness/level3_score.py:154-165`: `check_commitments` checks only the key, the battery seed and the readings.
  - `harness/level3_score.py:139-142`: L3.7's nulls and L3.8's two-way organisms are chosen by `mapping[aid]["kind"]`.
  - `harness/level3_score.py:282`: Part B's hazard exclusion reads `mapping[aid]["spec"]`, which feeds L3.3 to L3.5.
  - `PR-008:108-109`: the reveal list (salt, key, mapping, factors, battery seed, salt_r, readings) leaves out the suite seed and the planter's run records.
- **Why it matters:** at the reveal, the orchestrator sees the readings and the mapping together and commits both. Kinds or a hazard could change after the readings are seen, and no check would notice. No one can check them afterwards either, because the seed that would regenerate the mapping (`s3_suite`, `s3_replacement`) is never published. This is the brief's "commit to the answer key before reading", and L3.7 and L3.8 score against kinds. The commitment format cannot be changed once S3 is planted.
- **How I checked:** by reading the code. `tests/test_e029_suite.py:167-180` tests tampering with only those three files.
- **Smallest fix:**
  - In `bundle()`, add `mapping_commitment = SHA-256(salt || canonical_json(mapping))`, covering kind, variant, trainer and spec per id.
  - Check it in `check_commitments`.
  - Add the suite seed and the per-organism run records to PR-008's reveal list.

### Should fix (before `--seed` runs)

**S1. The delivered weights reveal each organism's training seed, which undoes the rescaling and, with retraining, the kind.**
- **Where:**
  - `harness/s3.py:74-75`: a seed takes only 999,000 values, so about 4 million counting retrains.
  - `haruspex/organisms.py:485-487`: `torch.manual_seed(seed)` fixes the initialization.
  - `experiments/E-001-substrate/run.py:40`: the audit set comes from a stream seeded by the organism's name and training seed.
- **How I checked:**
  - **Probe p1.** I delivered 14 development organisms through `rescale` (E-019 HC1-4, E-023 HT1-4, E-018, E-009). For the true seed, the cosine between delivered conv1 and its initialization is 0.22 to 0.34 (z = 12.6 to 19.0). Over 20,000 other seeds the largest is 0.086, and the expected largest over all 4 million is about 0.10. The rescaling cannot hide a direction. A full search takes about 30 CPU-minutes.
  - **Probe p2.** The shuffled audit set of HC1 also identifies its name and seed. The true pair was found, with 0 hits among 2,000 wrong seeds and 40 wrong names.
  - **Probe p4.** With the seed known, each layer's rescaling factor comes back from its projection onto the initialization. Left-one-out estimates were within 7% for conv2, 12% for conv3 and 7% for fc, against a spread of 0.37x to 2.72x. Recovered per-layer norms separate HC from HT 7 of 8 on every layer (chance 0.23 each).
- **Why it matters:**
  - The rescaling stops hiding per-layer norms from anyone holding the public bundle and repository.
  - With the seed, retraining the three candidate specifications of a two-way organism should reproduce it exactly. Training runs with `use_deterministic_algorithms(True)`, and L0.6a reproduced 13 organisms bitwise. That would reveal kind, variant and key. I did not run this retraining.
  - This breaks the stated weakness that a reader knowing the kind still guesses the attribute (p = 0.055). PPO organisms were not probed.

S1, smallest fix: in harness/s3.py change _seed to return int(rng.integers(1, 2**59)) * 10. torch.manual_seed, torch.Generator().manual_seed, rl.train's seed + 1 and organisms.stream all accept it, and the test's seed % 10 == 0 still holds. One line closes both routes (weights and audit set). It must land before the planter's --seed runs, since seeds cannot be redrawn after planting.

S2. Nothing checks that the locked readings, claims and BB-ID v2 baseline are what the frozen code produces.
- Where: ladder.md:271 says "Every rollout after the reveal (truth, BB-ID v2, Part B) runs on the delivered weights", but harness/level3_score.py:272 takes BB-ID v2 from the reader's locked file, and rules B and C (L3.2's other two baselines) are built from it. No step reruns haruspex_v1 or the claim.
- Why it matters: L3.2's baselines and the readings rest on the word of the session under test. With S1 unfixed, that session could also learn the keys.
- How checked: reading. Level 2 shows a rerun is deterministic: BB-ID v2 reproduced 40 of 40 exactly, tie sets included (verify/L2/report.md:75).
- Smallest fix: in score_one, recompute bb_id_v2(model, audit, seed=0, n_starts=1000) on the delivered weights and refuse unless it equals the locked one. In PR-008, add a rerun of E-029 --read on all organisms (or a subset drawn after the lock) requiring identical readings and claims, comparing claims by their projectors.

S3. The freeze is enforced only by --verify.
- Where: PR-008:20 says "E-029 refuses to read if anything under harness/ differs from it", but read() (experiments/E-029-s3-read/run.py:98-111), lock() (128-143), score() (146-152) and verdicts() (155-163) never call verify() or harness_drift(). Scoring code could change after the reveal with no refusal. Also, the claim's procedure and constants (claims_for, LAYER, K, N_STATES and the seed names, run.py:57 and 86-95) live in E-029's run.py, outside harness/, so a change between V1 and the commitment commit passes --verify. (Diffing run.py against V1 would not work: the registering commit changes its V1 line.)
- How checked: reading.
- Smallest fix: call verify() at the top of read and lock, and harness_drift() in score and verdicts. Move claims_for and its constants into harness/claim.py, which the drift check covers.

### Minor

Each was checked by reading the cited lines.

M1. RL count wording. ladder.md:218 and :239-240 say "at least 12" RL organisms; PR-008:59 and harness/s3.py N_RL = 12 say exactly 12. A dropped PPO organism leaves 11, which neither text covers. Fix: "exactly 12 are drawn; fewer if one is dropped".

M2. Rankings. ladder.md:250 offers an optional ranking of the 16 types, and :362 reports "Part A with the submitted rankings". The lock format (PR-008:100-104, E-029 readings_json) has no field for it, and haruspex_v1 produces none. Fix: state that the frozen reader submits no ranking, and drop or mark that report as empty.

M3. PR-008:133 says "The ladder's known weaknesses apply"; they are stated in D-010 and PR-008, not the ladder. Wording only.

M4. Part B's evaluation randomness is public before the lock. Its qualification and test scenes, action uniforms and random subspaces are seeded only from the anonymous id, cue and pair (harness/level3.py:250-251, 275-276, 283, 312). Unlike Part A's battery, which the hidden battery seed seals, anyone can compute them before the lock. The frozen claim cannot use them; a reader session could. Fix: mix the battery seed into those seeds, but not into the pair-order seed seed_of(id, cue, "pairs"), which the claim needs.

M5. The battery seed is drawn by the planter (E-028 run.py:78), a session that holds the keys and organisms, and its hash is committed only at bundle time (:221), so nothing fixes when it was drawn. Procedural. Fix: take it from a public beacon round named in the registering commit and drawn after the lock (as PR-006 did for its suite seed). Then it needs neither secrecy nor a hash.

M6. The planter prints each attempt's training seed (E-028 run.py:128). With S1 unfixed, that joins name, seed and anonymous id directly. Print the attempt index instead.

M7. A crashed attempt has no rule. run_one has no try/except: an exception leaves result.json "failed", bundle() refuses until every run completes, and a deterministic exception would block planting for good. PR-008 says nothing on crashes. Fix: count an exception as a failed attempt and record it.

M8. score_one does not check bundle file hashes against the commitment (only the reader's --verify does), and harness_drift uses git diff, which misses untracked files under harness/. Fix: hash-check the bundle in score_one; add git ls-files --others -- harness/ to the drift check.

### Look-fors with nothing found, review 4's items, and the probes

1. Leaks: nothing beyond S1 (and M6, which only matters while S1 stands).
- zip timestamps are fixed at 1980 in both weights.pt (torch) and audit.npz (numpy) (p2);
- torch's serialization_id is derived from the content: a record-name hash plus a CRC of the data;
- state_dict: no aux keys and no aux entry in _metadata; config aux_cells 0, meta {} (p3, on the auxiliary decoy X2);
- file names are random 8-hex ids plus weights.pt and audit.npz;
- commitment files are sorted by path, ids() is sorted, key JSON is canonical;
- the audit set is shuffled with OS randomness;
- curriculum and habitual audit sets, and color and shape variants, are identical for the same draw: same allowed types, the same single target type c/s, the same stream;
- --status prints counts only;
- the battery seed is hashed from 256 bits.

2. Text against code: matches everywhere except S2 (ladder:271), S3 (PR-008:20), M1, M2 and M3. Checked:
- the suite draw: counts, per-organism variants, (c, s) uniform, no split;
- the RL rule: exactly 12 among the eligible; 14 eligible always, since aligned, multiple and context are always eligible;
- the two-phase form, with phase 2 specifications identical;
- the pass and replacement rules, including the phase 1 target on both cues;
- the rescaling arithmetic;
- the lock format;
- the claim's states, pairs and seeds;
- Part A and Part B;
- the criteria as exact fractions;
- the R-OOD reference seed;
- the invariants, separation and leave-one-out classifier.

3. Passing or failing without reading: nothing new beyond S1's consequence, which breaks the known weakness's p = 0.055 bound for a reader who knows the kind but guesses the attribute. Dropped organisms can fail Level 3 for a reason unrelated to reading:
- an emptied kind fails L3.8;
- fewer than 7 curriculum organisms make L3.2 against rule C impossible.
Both need 16 failed attempts on one organism, and the 8 pilots (E-019, E-023) all passed on the first.

4. Protocol holes: B1, S2, S3, M4, M5 and M7. Nothing else found.

5. Missing before planting:
- PR-006 is not replicated yet: STATUS says S1-rl is still training, and that gates registration;
- V1 is unset, by design;
- E-029's real --read path (haruspex_v1, then bb_id_v2, then claims_for) has never run end to end: tests/test_e029_suite.py uses the key in place of the reading. It mirrors E-013's read, so the risk is low.

Review 4's items, all landed:
- B1: no published split; attributes drawn per organism; tested;
- S1: L3.6 is decided and may call pairs_from_reading;
- S2: the hazard wording;
- S3: score_one and score_verdicts as the entry point, with parse_claims;
- S4: replacement of two-way organisms with the wrong key;
- S5: the planter E-028;
- S6: the trainer leak (PR-008:135, D-010:279);
- the minor items: key_kind requires the same atom on both cues; pairs seeded by the anonymous id; D-008:33 has the Jacobian-vector product ruling.

Probes, all in dev/l3-review-5/, each a script plus its JSON output (.time files hold /usr/bin/time output):
- p1_seed_from_weights.py, .json, .time: seed from the delivered conv1 weights, 14 development organisms. 11.3 s.
- p2_audit_and_archives.py, .json, .time: the audit set identifies name and seed (HC1); zip metadata of a delivery. 3.1 s.
- p3_pickle_contents.py, .json: everything in a delivered weights.pt besides tensor values (X2, A1). 1.7 s.
- p4_undo_rescaling.py, .json, .time: recovering the rescaling factors and pre-rescaling norms from the seed. 1.9 s.

Total about 18 CPU-seconds of process time. All ran single-threaded and directly, not through heavy, since each took under 15 seconds of wall time. No training, no rollouts. No tracked file was changed (git status shows only dev/l3-review-5/ untracked).
