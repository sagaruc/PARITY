# Engineering notes — defending PARITY to judges

## Architecture

```
index.html  →  app.py (sessions, localhost HTTP)  →  engine.py (questions, scoring, findings)
                              └→  coach.py (fixed guidance + optional Groq rewrite)
```

`engine.py` is pure Python with no network access and no randomness in the browser flow. The answer key never leaves the server before the report.

## Decisions

**1. Rules, not a model, decide findings.** The same answers always give the same result, and every result traces to a rule a teacher can read.

**2. AI is downstream only.** `coach.py` receives a copy of the report and returns text. Nothing it returns is read by scoring. A test passes it a coach that tries to overwrite the result.

**3. Diagnose before fixing.** The old handler hid the error. A request with a fake key showed that the default Python User-Agent was blocked (403, code 1010), while a custom one reached Groq (401). The model was checked against Groq's documentation and was not the problem.

**4. A new finding instead of looser thresholds.** "All tested formats" needs all of: the low-score route, both concept and calculation follow-ups wrong, and an error in every format. The older, narrower rules are checked first. A comparison over 8,164 patterns shows nothing else changed.

**5. The label says "cause uncertain".** All-wrong answers can come from the skill, the language, attention, guessing or unfamiliarity. The data cannot separate these.

**6. Offline first.** Every finding has checked English and Hindi guidance. The demo still works if Wi-Fi or Groq fails.

**7. Fail closed on AI output.** A reply with diagnostic wording, the wrong language or a cut-off ending is replaced by the fixed guidance. This reduces risk; it does not prove the text is correct.

**8. Send as little as possible.** The key is attached as a header that is not forwarded on redirects. Logs hold a category, status and error code with secrets redacted.

**9. Standard library only.** Nothing to install, no supply-chain dependencies, small package.

## Likely judge questions

**Is this a diagnostic test?** No. It is an exploratory tool that suggests what to practise and what to investigate next.

**Why no confidence score?** There is no calibration data, so any percentage would be invented.

**What does counterbalancing do?** It stops question position and number choice from always favouring one format. It does not make the languages equally difficult.

**Does it prove a language barrier?** No. Even the strongest label says "possible". It rests on three academic items and one vocabulary item.

**What would validation need?** Bilingual expert review, cognitive interviews, many more items, and a study comparing findings with independent teacher judgement.

**Can a student score by always picking the same button?** Not across groups: the correct choice moves between A, B and C by pilot group. A single guess is still right one time in three.

**Biggest weakness?** Very few items. Say this before a judge finds it.
