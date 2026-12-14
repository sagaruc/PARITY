# Changelog

## v0.9 — 14 December 2026

### Assessment
- Evidence rule A: a setup finding also needs a second correct calculation; a computation finding is withheld when both starting calculations were right. 196 of 8,164 answer patterns changed, all to "inconclusive". No threshold, routing rule or question changed.

### Student-facing wording
- Report headings no longer name a difficulty or barrier. For example "Possible computation difficulty" is now "Worth checking: carrying out the calculation".
- New sections: "What you answered" (observed), "What it might mean" (marked unconfirmed) and "How much this rests on".
- The report states when a reading depends on one three-choice answer.
- "Difficult in every format" became "errors in every question format" in the built-in guidance.
- New module `wording.py`. It is display only; internal finding names are unchanged.

### Benchmark
- New `benchmark/`: separate rule oracle, synthetic profiles, scenario import, exports, and the evidence-rule study. Original and intermediate results preserved.

### Tests
- Product tests: 84 → 93. Two older tests gained a second correct answer so they still exercise the setup finding under rule A. The page version assertion now expects v0.9.
- Benchmark tests: 17.

### Upgrade notes
Restart the app. Do not pool findings collected before and after v0.9.

## v0.8 and earlier
See README.md, V08_AUDIT.md and the v05_ documents.
