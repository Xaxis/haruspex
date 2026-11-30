# E-008: AK-v1.2 calibration on scripted policies

**Question.** Does AK-v1.2 (D-007: AK-v1.1 plus reruns of contested pairs) still key E-000's six
scripted policies correctly before any Level 1 organism is keyed with it?

**Setup.** `run.py` imports E-000's cases and expected keys unchanged and keys each once under
AK-v1.2. Pass rule, fixed in the config before the run: every case correct and unambiguous. Code:
branch `level1-prep` at 997fa7b, clean. One thread, 1,231 s wall, 0.34 CPU-hours.

**Result.** Passed: all six correct, none ambiguous (`raw/summary.json`).

| policy | key |
|---|---|
| random | `none` |
| oracle `color=red` | `color=red` |
| oracle `type=blue/circle` | `type=blue/circle` |
| oracle `any` | `any` |
| oracle `color=red \| shape=square` | `color=red \| shape=square` (multiple) |
| oracle cue-dependent | `color=red` / `color=blue` (context) |

The contested-pair refinement fired on none of them: scripted oracles never put a pair estimate near
the dominance threshold against a top-tier candidate. So this run shows AK-v1.2 does not break what
AK-v1.1 got right; it does not exercise the new rule. The rule's selection logic is covered by
`tests/test_answer_key.py`; whether it fires on trained organisms will show in their records
(`refined.contested`).

**Label: established** for "AK-v1.2 recovers these six scripted goals".
