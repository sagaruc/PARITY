# Changelog

## v0.5 — 13 December 2026

### Fixed
- **AI coach always fell back.** Groq's Cloudflare layer returned `HTTP 403 error code: 1010` to Python's default User-Agent, before any key check. Requests now send `User-Agent: PARITY/0.5`.
- The underlying error was swallowed. Failures are now categorised, logged with secrets redacted, and summarised safely on screen.
- All-incorrect answers showed "No clear pattern yet" with generic advice.
- An academic-English follow-up error was described as "consistent with a wording difficulty" even when other formats also had many errors.
- A Hindi fallback showed English text.
- The correct answer to both multiple-choice follow-ups was always A. Its position now depends on the pilot group. Do not pool follow-up choice letters with data collected under v0.4.
- An answer such as `1e999999999` could freeze the server. Exponent notation is now refused.
- On Windows a second copy of the server could silently share port 8765, so an old version might answer the browser.
- `demo.py` crashed when its output was redirected on Windows.
- The coach language menu reset to English after generating.

### Added
- Finding "difficulty observed across all tested formats; cause uncertain", with foundational practice (10% and 50%).
- Fixed English and Hindi worked examples for every finding, available offline.
- Observations for the maths follow-up route, including when follow-ups differ from starting answers.
- `python coach.py` connection check.
- Checks on AI replies: diagnostic wording, wrong language, cut-off replies and markup.
- `test_regression.py` (36 tests).

### Changed
- AI prompt asks for short sentences, numbered steps and plain text, and receives a fixed teaching focus matched to the finding.
- `include_reasoning: false`, temperature 0.3, token limit 800 → 1600, timeout 15 s → 20 s.
- Version label v0.5.

### Unchanged
- Question wording (only choice order moves), baseline counterbalancing, routing thresholds, the two follow-up pattern rules, the format-gap and wording rules, model (`openai/gpt-oss-120b`), page layout and styling, and the 25 original tests.
