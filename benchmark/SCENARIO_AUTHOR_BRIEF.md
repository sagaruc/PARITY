# Writing independent scenarios (VISION, ULTRON or a human reviewer)

To keep your scenarios independent, **do not read `engine.py`, `spec.py`, the built-in scenarios or PARITY's rule tables before writing them.** This page is all you need.

## The task

PARITY asks a student to find a percentage of an amount, in four forms, two questions each:

- `academic`: formal English ("A contribution amounts to 20% of a base amount of ₹150…")
- `simple`: plain English
- `hindi`: Hindi
- `symbolic`: "Calculate (20/100) × 150."

It may then ask follow-ups. Supply an answer for every one you think matters:

- `academic_followup`, `simple_followup`: one more word problem in that form
- `vocab`: what "amounts to" means (three options)
- `setup`: choose the correct expression (three options)
- `compute`: work out a fraction of a number
- `symbolic_followup`: one more symbolic calculation

Which follow-ups appear depends on the starting answers. A scenario fails with an error if a follow-up is asked and you gave no answer, so giving all six is safest.

## Possible findings

`NONE_OBSERVED`, `FORMAT_GAP` (worse in formal English, cause uncertain), `WORDING` (formal wording may be a barrier), `SETUP`, `COMPUTATION`, `BROAD` (difficulty in every form, cause uncertain), `INCONCLUSIVE`.

## File format

Save one file as `benchmark/scenarios/external/<source>.json`:

```json
{
  "schema": "parity-benchmark-scenarios/1",
  "synthetic": true,
  "source": "VISION",
  "scenarios": [
    {
      "id": "example_1",
      "basis": "independent_judgement",
      "group": "all",
      "description": "What this synthetic student is like",
      "baseline": {"academic": "00", "simple": "11", "hindi": "11", "symbolic": "11"},
      "followups": {"academic_followup": 0, "simple_followup": 1, "vocab": 0,
                    "setup": 1, "compute": 1, "symbolic_followup": 1},
      "expected": ["FORMAT_GAP", "WORDING"],
      "must_not": ["SETUP", "COMPUTATION"],
      "rationale": "Why a teacher would expect this"
    }
  ]
}
```

- `"10"` means first question right, second wrong. `1` is right, `0` is wrong.
- `expected`: one code, or a list of acceptable codes.
- `must_not`: findings that would be harmful to show. These are counted as false positives.
- Use `independent_judgement`. A mismatch is then reported as a disagreement for people to discuss.
- Use only invented students. Never enter real student responses or names.
