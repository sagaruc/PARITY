# PARITY — Intelligence Beyond Language

**An exploratory bilingual mathematics assessment prototype**  
Ryze Hacks 2026 · Accessible Education · v0.9

What if a wrong answer reflects the wording of a question rather than the mathematics it intends to test? PARITY compares responses across academic English, plain English, Hindi and mathematical notation. It investigates possible barriers, shows the evidence and its limits, and offers targeted practice rather than treating a short assessment as a definitive diagnosis.

## What works today

- **Assessment Lab:** percentage questions in four formats, with counterbalanced starting questions and adaptive follow-ups.
- **Evidence Explorer:** item-level responses, verified numeric answer keys, matched question-family metadata and transparent explanations of findings.
- **Learning support:** bilingual built-in explanations, fresh practice questions and an optional consent-based Groq coach. AI never determines scores or findings.
- **Adaptive Learning Lab:** 54 authored practice items in percentages, ratios and basic algebra, with English and Hindi versions and three intended difficulty levels. Practice is separate from the assessment.
- **Local-first operation:** the core experience works offline, without an account or an API key.

## Run the demo

Install Python 3.9 or newer (tested on Python 3.12 and 3.13 in the release records). No additional packages are required.

1. Download or clone this repository, and extract all files if downloaded as ZIP.
2. On Windows, double-click `START_PARITY_OFFLINE.bat`. For optional AI coaching, use `START_PARITY_AI.bat` and enter your own Groq API key at the hidden prompt.
3. Alternatively, from the project folder run:

```sh
python app.py
```

Open `http://127.0.0.1:8765` if the browser does not launch. Keep the terminal open. For AI mode, use `python app.py --ai`.

**Local demo only.** The server intentionally rejects external connections. Do not expose it directly to the internet. See [deployment guidance](DEPLOYMENT.md).

## Architecture

```text
Browser UI (HTML / CSS / JavaScript)
              |
Local Python HTTP API (app.py)
              |
Deterministic assessment (engine.py) -> evidence wording (wording.py)
              |                         |
              |                         +-> optional coaching (coach.py)
              +-> separate practice lab (learning.py)

Independent benchmark folder -> documented rule oracle + synthetic profiles
```

The engine validates numeric answers using exact rational arithmetic. Rules select follow-up questions and produce descriptive findings; a separate wording layer communicates the evidence and uncertainty. The optional AI coach explains built-in guidance and cannot change the assessment.

## Engineering evidence

| Check | Result |
|---|---:|
| Product tests | 93 passed |
| Benchmark tests | 17 passed |
| Exhaustive answer-pattern evaluations | 8,164; 0 rule-conformance failures |
| Synthetic sessions | 8,000 (8 invented profiles, 1,000 each) |

The benchmark revealed a weakness: a student who struggles in every format can guess a setup question correctly and receive an overly specific finding. A conservative evidence rule reduced wrong specific findings for that invented profile from **32.0% to 27.1%** at seed 2026. It also reduced supported findings for a separate computation-gap profile from 63.0% to 61.3%. Original and revised results are preserved.

**These are synthetic engineering results, not real-world diagnostic accuracy.** The profile probabilities were invented, and the separately written oracle was authored with knowledge of the original engine.

Reproduce the tests and benchmark from the repository root:

```sh
python -m unittest discover
python -m unittest discover -s benchmark/tests
python benchmark/run.py --seed 2026 --trials 1000 --out benchmark/results_reproduced
```

Read [benchmark methodology](benchmark/README.md), [v0.9 results](benchmark/results_v09/report.md) and [the evidence-rule study](benchmark/evidence_study/REPORT.md).

## Limitations and responsible use

- This is not a validated diagnostic, grading or ability-estimation instrument. No real learner pilot or bilingual teacher review has been completed.
- The diagnostic assessment covers percentages only. Ratios and algebra are practice topics.
- Question equivalence and thresholds are uncalibrated; some response patterns cannot distinguish guessing from knowledge.
- Report summaries are currently English-only. Built-in learning guidance and practice support Hindi and English.
- Live AI responses in this release and formal accessibility testing remain outstanding. AI output can be incorrect; offline guidance is available.

See [LIMITATIONS.md](LIMITATIONS.md) for the full disclosure. Future work includes human review, bilingual report localization, larger learner pilots and stronger evidence requirements.

## Development and AI disclosure

PARITY was developed for Ryze Hacks 2026 as a new project. ChatGPT and Claude assisted with architecture, code generation, testing and review; VISION and ULTRON assisted with research and adversarial critique. The student entrant directed product decisions and local testing. The Groq API is optional at runtime. No personal student data are included in the benchmark. API keys must never be committed.

## Documentation

- [START_HERE.txt](START_HERE.txt) — quick start
- [CHANGELOG.md](CHANGELOG.md) — release changes
- [TEST_RESULTS_v09.md](TEST_RESULTS_v09.md) — recorded test results
- [RELEASE_HISTORY.md](RELEASE_HISTORY.md) — original release notes
- [LIMITATIONS.md](LIMITATIONS.md) — measurement and software limitations
- [DEPLOYMENT.md](DEPLOYMENT.md) — local operation and hosting constraints
