# PARITY assessment benchmark (SYNTHETIC data only)

Tests the rules in `engine.py` against a separately written oracle and invented student profiles. It is not part of the app, changes no production file and needs no network or packages.

## Run

From the PARITY folder:

```powershell
python benchmark/run.py --seed 2026 --trials 1000
```

```powershell
python -m unittest discover -s benchmark/tests
```

The second command tests the benchmark itself (17 tests, under a minute). The product's 93 tests run with `python -m unittest discover`; they do not include these.

Options: `--engine-dir` (benchmark another version), `--scenarios`, `--out`.
Exit codes: `0` conforming, `1` rule defect or rule-scenario failure, `2` unreadable scenario or unrecognised question.

## What it measures

| Part | Question it answers | Fails the run? |
|---|---|---|
| Conformance | Does the engine do what the documented rules say, on every pattern and group? | Yes |
| Rule scenarios (`basis: documented_rules`) | Do named boundary cases still hold? | Yes |
| Judgement scenarios (`basis: independent_judgement`) | Does an independent reviewer agree with the output? | No: reported as disagreement |
| Synthetic profiles | How often is a specific finding wrong for an invented trait? | No: a measurement |

The same seed, engine and Python give byte-identical exports: `results.json`, `report.md`, `synthetic_trials.csv`, `scenario_results.csv`, in `benchmark/results/`.

## Files

| File | Role |
|---|---|
| `spec.py` | Oracle. Imports no production code |
| `adapter.py` | Only file that loads `engine.py`; derives answer keys from question text |
| `profiles.py` | Invented profiles and their probabilities |
| `loader.py` | Strict scenario validation |
| `run.py` | Runner and exports |
| `scenarios/external/` | Put VISION and ULTRON files here |
| `SCENARIO_AUTHOR_BRIEF.md` | Give this to scenario authors, and nothing else |

## After evidence rule A (adopted 14 December 2026)

Spec version 2 includes rule A. At seed 2026: broad difficulty wrong specific 32.0% → 27.1%, computation gap 10.0% → 9.1% (correct findings 63.0% → 61.3%). `--engine-dir benchmark/engine_before_rule_A` now reports 196 conformance failures, as expected.

## Baseline result before rule A (seed 2026, 1000 per profile, engine v0.8)

- Conformance: 0 failures in 8,164 evaluations.
- Broad difficulty is labelled as a narrower problem in **32%** of cases (computation 253, setup 67 of 1000). One three-option guess on the setup item is enough to produce "computation difficulty".
- A computation gap gets a wrong specific finding in 10% of cases.
- Secure students with careless slips or fatigue get a wrong specific finding in 6% and 10% of cases, mostly "academic-English gap".
- Difficulty limited to Hindi is almost always "inconclusive": the product has no finding for it.

Thresholds were not changed. These are properties of very short assessments to discuss and disclose. The original exports are preserved in `results_original_v08/`, and `evidence_study/REPORT.md` compares stricter evidence rules (run with `python benchmark/evidence_study/study.py`).

## Limitations

- **Every student here is invented.** Profile probabilities are guesses, so the percentages show how the rules react to those guesses, not how often the product is wrong for real learners. No accuracy, sensitivity or specificity claim can be drawn from them.
- **The oracle is not fully independent.** It implements the documented rules, but its author had also read the engine. It catches drift and regressions, not a flaw the rules themselves contain. Independent judgement scenarios are needed for that.
- "Supported finding" for each profile is a design judgement, recorded in `profiles.py`. "Inconclusive" counts as neither right nor wrong, so read the false-positive rate together with the abstention rate.
- Responses are independent coin flips (apart from a simple fatigue slope): no learning, misconceptions that carry across items, or language proficiency model.
- Only the percentage assessment engine is covered: not the web interface, AI coach, Learning Lab, practice retest, question quality or translation quality.
- The adapter reads current question wording. New wording stops the run with an error until a pattern is added.
- With 1000 trials, expect rates to move by a few points between seeds.
- The exit code does not limit false-positive rates; decide any acceptance limit before looking at new results.
