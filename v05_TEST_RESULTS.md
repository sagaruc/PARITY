# Test results — v0.5 (13 December 2026, Windows 11)

## Automated tests

`python -m unittest -v`: **61 passed, 0 failed** on Python 3.12.10 and 3.13.

| File | Tests | Covers |
|---|---|---|
| test_engine.py (original) | 13 | Routing and findings |
| test_web.py (original) | 6 | Counterbalancing and session flow |
| test_coach.py (original) | 6 | Consent, fallback, minimal payload |
| test_regression.py (new) | 36 | Below |

New coverage:
- All-incorrect in all four groups, its practice flow, and the cases that must not get the new label
- All-correct in all four groups
- Contradictory follow-up responses
- Correct choice position differs across groups; the app scores the order it shows; order does not change findings
- Every right/wrong combination for group A, with rule invariants and determinism
- API failures: 401, 403 (Cloudflare 1010), 404, retired model, 429, 500, 503, network, timeout, dropped and malformed replies, empty and cut-off replies
- Secrets: key and organisation ID kept out of logs; malformed keys never sent or echoed
- AI replies with diagnostic claims or the wrong language are discarded
- A coach that tries to edit the report cannot change the stored result
- Offline guidance in both languages, with its arithmetic checked
- A full localhost HTTP journey

One line, `Unexpected coaching error: RuntimeError`, appears during the run. It is expected: an original test forces that error.

## Old-versus-new engine comparison (one-off check)

v0.4 and v0.5 were run over every right/wrong pattern in all four groups (8,164 evaluations):
- Question text and answers in the default order: identical (the browser now reorders choices by group)
- Routing: identical
- Findings: 548 changed, all from `inconclusive` to the new all-formats finding. No other change.

## Browser check (local server, fake API key)

- All-incorrect journey showed the new title, scores and guidance
- Hindi coach request reached Groq, returned HTTP 401, and showed Hindi fallback text with the reason "Groq did not accept the API key."
- Server log showed status and error code, and no key
- Practice completed 2/2; no browser console errors

## Groq diagnosis (probe with a fake key)

| Request | Response |
|---|---|
| Default Python User-Agent | HTTP 403, `error code: 1010` (blocked) |
| Custom User-Agent | HTTP 401, `invalid_api_key` (reached Groq) |

## Live Groq check (real key, run by the team, 13 December 2026)

`python coach.py` returned `OK` for both English and Hindi, using sample guidance. The arithmetic in both replies was correct on inspection. One Hindi line was loosely worded ("25% = 30 सेब", omitting "of 120").

Devanagari looks broken in the Windows terminal because the terminal does not join the characters correctly. The browser renders it properly.

## Not tested
- A live AI reply shown in the browser page (the same function is used, tested there with a fake key)
- Python 3.9–3.11, macOS, Linux, mobile browsers, screen readers
