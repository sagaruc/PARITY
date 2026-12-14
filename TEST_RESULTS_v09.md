# Test results — PARITY v0.9 (14 December 2026, Windows 11)

## Automated

| Suite | Command | Result |
|---|---|---|
| Product | `python -m unittest discover` | 93 passed on Python 3.12.10 and 3.13 |
| Benchmark | `python -m unittest discover -s benchmark/tests` | 17 passed on Python 3.12.10 |
| Conformance | `python benchmark/run.py --seed 2026 --trials 1000` | 0 failures in 8,164 evaluations; 44 of 44 rule-scenario runs pass |

The line `Unexpected coaching error: RuntimeError` during product tests is expected: a test forces it.

## Scoring unchanged by the v0.9 wording

The v0.9 benchmark run (`benchmark/results_v09/`) has profile and scenario results identical to the post-rule-A run (`benchmark/results_rule_A_v08/`).

## Preserved benchmark results

| Folder | Contents |
|---|---|
| `benchmark/results_original_v08/` | Before rule A (with checksums) |
| `benchmark/results_rule_A_v08/`, `benchmark/results/` | After rule A, before wording changes |
| `benchmark/results_v09/` | This release |
| `benchmark/evidence_study/results/` | Candidate-rule comparison |

## Browser check
Offline-style local server, one computation-pattern journey (all wrong except the setup answer): the report showed the new heading, observations, unconfirmed reading and evidence basis, with no console errors.

## Not tested
- Windows `.bat` launchers, live Groq replies and the Learning Lab in a browser for this release
- Phones, screen readers, macOS, Linux, Python 3.9 to 3.11
- Any real learners
