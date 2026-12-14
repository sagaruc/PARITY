# PARITY v0.9

Exploratory percentage assessment in English, Hindi and symbols. Start with START_HERE.txt. See CHANGELOG.md, TEST_RESULTS_v09.md, LIMITATIONS.md, DEPLOYMENT.md and benchmark/README.md.

## Earlier release notes: v0.8 local pre-release hardening

## Update, 14 December 2026: evidence rule A

The assessment now needs more evidence before naming a specific maths difficulty:
- "Possible percentage-setup difficulty" also needs a second calculation success (a starting symbolic item or the symbolic follow-up).
- "Possible computation difficulty" is not reported if both starting symbolic items were correct.

Otherwise the result is "inconclusive", with the reason shown. Across all 8,164 answer patterns, 196 findings changed, all from a specific finding to "inconclusive". Questions, routing and other rules are unchanged. Two existing tests that expected the old setup rule now supply the second success. `python -m unittest discover` runs 89 tests. The previous engine is in `benchmark/engine_before_rule_A/`. Do not pool results collected before and after this change. Evidence and limits: `benchmark/evidence_study/REPORT.md`.

Start using the same Windows launchers as before. Keep the v0.7 folder as a backup.

Changes: strict endpoint-specific JSON field/type checks, malformed/duplicate JSON rejection, request size/content-type checks, local Host and Origin restrictions, CSP with hashed inline scripts, frame/referrer/permissions headers, no raw request path logging, generic unexpected error responses, 30-minute idle session expiry (cleanup on later API requests), a cap of 200 active sessions and AI request limits (6 uncached attempts per session per 10 minutes, 20 globally per minute). Built-in guidance remains available. Corrected the English and Hindi fraction multiplication explanation. Assessment rules and layout otherwise unchanged.

Tests: `python -m unittest discover -v` — 84 tests passed (72 retained and 12 new). Two HTTP test helpers now explicitly send application/json; the version assertion was updated. Real browser navigation was blocked by the development environment, and live Groq/Windows launch were not retested. This local server is not approved for public exposure. A production host needs HTTPS, production-grade serving and a separate abuse/privacy/security review. The application remains an exploratory educational prototype; pilot testing and human language review are pending.

## Earlier versions (historical)

# v0.7 — Interface redesign

New responsive layout, overview, step navigation, separate evidence, coach and practice panels, light/dark theme. All Python engine and coach files are unchanged from v0.6. Navigation is session-based; no account or persistent dashboard.

# PARITY v0.6 — local research prototype

Built on the supplied working v0.5 package. No additional dependencies. Python 3.9+.

## Start on Windows
Extract the full ZIP to a new folder. Stop v0.5 using Ctrl+C. Double-click `START_PARITY_AI.bat`, paste your own Groq API key into the hidden prompt, and press Enter. For offline mode, use `START_PARITY_OFFLINE.bat`. You can also run `python app.py --ai` or `python app.py` from this folder. The server listens on localhost port 8765. Do not publish your key.

## What's new
- Evidence Explorer: filter response records by format, assessment stage and correctness. Expand each item to see answer, answer key, matched-family identifier, intended difficulty and review status. These data are descriptive, not an ability estimate.
- Question integrity metadata: exact rational answer keys for numeric items, authored keys for choice items. Human review and psychometric calibration are explicitly pending.
- Adaptive Learning Lab: 54 authored mathematical practice items, each with English and Hindi wording and worked feedback (108 language versions). Three topics: percentages, ratios, basic algebra. Three intended difficulty levels. Six items per session, no repeated IDs. Two consecutive correct answers raise the level; an incorrect answer lowers it. Learners can choose their language and starting level. Feedback is immediate; the next question is requested explicitly.
- Learning is separate from assessment. The assessment still tests percentages only; the new ratios and algebra questions are practice, not diagnostic items. Existing counterbalancing, routing rules, retest, coaching, privacy and offline fallback are retained. Lab history is temporary and is cleared when returning to the assessment. The anonymous assessment export is still separate from the lab.
- Existing optional AI coach remains limited to the percentage assessment and fixed guidance, with consent. New lab explanations are authored and work offline.

## Test
`python -m unittest discover -v`
72 automated tests passed in the development environment (61 existing tests, with the web version assertion updated, plus 11 new tests). Includes numeric key checks from the English stems, checks matching numeric values in Hindi, exhaustive six-answer learning patterns, and localhost HTTP journeys. JavaScript syntax checked with Node. Browser navigation was blocked by environment policy, so interactive frontend and Windows launcher still need local testing. The previous user's live English Groq test was successful in v0.5; no live API call was made for v0.6. Hindi language accuracy and live coach output need human checking.

## Limits
This is not a scientifically validated diagnostic or grading tool. Intended difficulty levels, linguistic equivalence, fairness, and all thresholds need review/pilot testing. No student data are included. Local server only; public deployment requires security review. The old v0.5 documents are included as historical context; this README supersedes their launch and version information.
