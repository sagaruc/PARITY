# PARITY benchmark report

> **SYNTHETIC BENCHMARK DATA. No real students. These results describe rule behaviour under invented assumptions; they are not evidence of diagnostic accuracy.**

Seed `2026`, 1000 synthetic students per profile. Engine `0a72d20a2559`. Spec 2 (v0.8 rules plus evidence rule A). Python 3.12.10.

## Conformance with the documented rules

8164 exhaustive evaluations, **0 failures**.

## Synthetic profiles

| Profile | Supported | False positive | Missed | Abstained |
|---|---|---|---|---|
| proficient | 78.5% | 0.5% | 0.0% | 21.0% |
| careless | 16.6% | 6.0% | 0.0% | 77.4% |
| academic_wording | 88.6% | 0.1% | 1.8% | 9.5% |
| hindi_reading | 0.0% | 0.2% | 1.4% | 98.4% |
| setup_gap | 49.5% | 1.6% | 0.0% | 48.9% |
| computation_gap | 61.3% | 9.1% | 0.0% | 29.6% |
| broad_difficulty | 60.7% | 27.1% | 0.0% | 12.2% |
| fatigued | 8.0% | 9.8% | 0.0% | 82.2% |

False positive: a specific finding that does not describe the invented trait. Missed: "no difficulty" for a profile that has one. Abstained: "inconclusive".

## Scenarios

| Source | Basis | Pass | Fail | Disagreement | Error | Forbidden finding |
|---|---|---|---|---|---|---|
| PARITY-builtin | documented_rules | 44 | 0 | 0 | 0 | 0 |
