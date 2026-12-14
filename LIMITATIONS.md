# PARITY v0.9 — remaining limitations

PARITY is an exploratory educational prototype. It is **not** a diagnostic or grading tool.

## Measurement
- Two starting questions per format, on one skill. One slip can change a result.
- "Carrying out the calculation" depends on one correct three-choice setup answer. A guess is right about one time in three.
- "Writing the calculation" depends on one missed setup answer.
- In synthetic tests, students weak in every format still receive a narrower finding about 27% of the time (32% before evidence rule A). These are invented students, not measured accuracy.
- Thresholds are unvalidated. No pilot data, calibration or confidence score exists.
- Hindi and plain-English items are not matched for difficulty. No bilingual teacher has reviewed the questions, guidance, lab items or the new report wording.
- There is no finding for difficulty limited to Hindi, or for doing better in formal English than in other formats.
- The correct choice moves by pilot group; four groups cannot balance three positions exactly.

## Wording and language
- The report summary is in English only, although the product is meant for Hindi readers too. Built-in coaching and lab feedback are bilingual.
- The new wording has not been tested for comprehension with learners.
- Exported reports keep internal labels such as `possible computation difficulty` in the `finding` field. Show people the `summary` field.

## AI coach
- AI arithmetic and Hindi quality are not automatically checked; the safety filter is a keyword heuristic.
- A live reply in the v0.9 browser page has not been verified.

## Software
- Local use only: no HTTPS, authentication, database or production server. See DEPLOYMENT.md.
- Sessions live in memory and are lost when the server stops.
- No formal accessibility or security audit.
- Windows launchers, macOS, Linux and phones were not tested for v0.9.

## Benchmark
- Its oracle was written by someone who had read the engine; no independent scenarios (VISION, ULTRON) have been supplied.
- Profile probabilities are invented.
