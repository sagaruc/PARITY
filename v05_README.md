# PARITY v0.5 — local browser prototype

PARITY explores whether percentage difficulties may be associated with wording, concepts or calculation. It compares four representations of the same skill and applies fixed, inspectable rules. It is **not** a validated diagnostic.

## Install and run (Windows PowerShell)

Needs Python 3.9 or newer (tested on 3.12 and 3.13). No packages to install.

1. Unzip `parity_web_v0.5.zip` and open PowerShell in the `parity_web_v05` folder.
2. Close any older PARITY window first (Ctrl+C).
3. Offline, no key needed:

```powershell
python app.py
```

4. With the optional AI coach (you are asked for the key; it is hidden and not saved):

```powershell
python app.py --ai
```

The browser opens at http://127.0.0.1:8765. Keep the command window open. Ctrl+C stops it.

## Check the Groq connection before a demo

```powershell
python coach.py
```

This sends two small requests (English and Hindi) containing only sample text. It prints `OK` with the explanation, or `FAILED` with a category and a log line showing the HTTP status and Groq error code.

| Category | What to do |
|---|---|
| `invalid_key` | Copy the key again from console.groq.com. In the old Windows console, Ctrl+V may not paste into the hidden prompt; right-click instead or use Windows Terminal. |
| `forbidden` | A network, VPN or account setting is blocking the request. |
| `model_unavailable` | Check model permissions in the Groq console. |
| `rate_limited` | Wait a minute. |
| `network`, `timeout` | Check the internet connection. |
| `truncated`, `empty_response`, `rejected_output` | The model reply was unusable; try again. |

## Run the tests

```powershell
python -m unittest -v
```

`python demo.py --mixed` still runs the older command-line example with fictional responses.

## Privacy

- No names or contact details are requested. Session data stays in the local server's memory until it stops; exporting saves a copy on your device.
- The AI request happens only after consent. It sends the fixed guidance for the finding and the chosen language: no answers, scores or session tokens. The guidance does reveal which kind of finding was reached. Groq may process or retain requests under its own policies; use offline mode for a pilot.
- The key is read from the hidden prompt or `GROQ_API_KEY`. It is never logged, sent to the browser or written to disk.
- Run on localhost only. It is not ready for public hosting.

## How results are decided

The browser uses four counterbalanced groups for the eight starting questions. Each format occurs once in each within-block position across the groups, and each number is used once per format per block. Follow-ups and practice are adaptive, not counterbalanced, except that the group moves the correct choice in the two multiple-choice follow-ups between A, B and C.

| Finding | Rule |
|---|---|
| No difficulty observed | 8/8 starting questions correct |
| Academic-English gap (cause uncertain) | Academic English at most 1/3 and other formats at least 6/7, including follow-ups |
| Possible wording barrier | The gap rule, plus academic 0/3 and the vocabulary item wrong |
| Possible setup difficulty | 3 or fewer of 8 correct; setup follow-up wrong, computation right |
| Possible computation difficulty | 3 or fewer of 8 correct; setup right, computation and symbolic follow-ups wrong |
| Difficulty in all tested formats (cause uncertain) | 3 or fewer of 8 correct; setup and computation wrong; every format has at least one error |
| No clear pattern yet | Everything else |

All thresholds are unvalidated pilot rules.

## Remaining limitations

**Measurement**
- Two starting items per format is a very small sample. One slip can change the result.
- Each multiple-choice follow-up has three options, so a guess is right one time in three. Its correct position depends on the pilot group (four groups cannot balance three positions exactly).
- One setup item and one computation item decide those findings. A lucky guess on the three-option setup item changes the finding.
- The Hindi items use a fairly formal word (योगदान) while the plain-English items are deliberately simple. Difficulty has not been matched across languages.
- Symbolic items give the operation, so they are not equivalent to the word problems.
- No bilingual teacher has yet reviewed the items or the new Hindi guidance.

**AI coach**
- Live replies have been checked only once per language, with `python coach.py` and sample text (13 December 2026). Wording varies between requests; that Hindi reply wrote "25% = 30 सेब" without saying "of 120".
- AI arithmetic and Hindi quality are not automatically checked. The safety filter is a keyword and script heuristic. The page tells learners to check for errors.

**Software**
- English-only interface and report text; guidance is bilingual.
- No persistence; at most 1000 sessions per server run; no authentication.
- No formal accessibility audit or screen-reader testing has been done.

## Suggested formative pilot (not a validation study)

1. Before recruiting, ask a bilingual maths teacher or competent bilingual reviewer to check item meaning, naturalness, numerical difficulty, vocabulary, keys and the Hindi guidance. Revise and freeze the item bank before data collection. No review is claimed yet.
2. Invite 4–8 consenting adults who are comfortable attempting Hindi and English. Participation is optional, not graded, and they can stop. Use groups A–D in rotation; never select groups based on answers. Do not record names, audio or video without separate permission. Keep raw exports private and report only anonymized, aggregate observations.
3. Participants complete the assessment independently. Do not coach or reveal correctness during the baseline. Ask afterward which wording was confusing and how they chose the operation. Keep 2–3 separate think-aloud interviews out of the unassisted counts.
4. Compare each participant's baseline academic-English count (out of 2) with plain English and Hindi separately. Count how many did better, the same or worse. Do not combine adaptive follow-ups into baseline comparisons. Record incomplete sessions separately.
5. Report the actual number of participants, item changes and limitations. Make no claims of statistical significance, accuracy, population inference or causal improvement.

Method references:
- International Test Commission, test adaptation guidelines: https://www.intestcom.org/page/14
- Zeelenberg & Pecher (2015), counterbalancing: https://pubmed.ncbi.nlm.nih.gov/24903688/
- University of Kansas, Cognitive Labs: https://c3be.ku.edu/news/article/cognitive-labs
