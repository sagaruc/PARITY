# Evidence requirements for specific findings (SYNTHETIC study)

No real students. The study itself changed no app code, threshold or question.

**Update, 14 December 2026:** rule A was then adopted in `engine.py`. "Current" below means the rules before adoption. The study numbers still reproduce exactly; the only later edit to `candidates.py` points it at the preserved old rules (`expected_finding_v1`). Full numbers: [results/tables.md](results/tables.md).

## Cause of the weakness

In the original run, 320 of 1,000 simulated struggling students got a wrong specific finding:

| Evidence behind it | Count | Finding |
|---|---|---|
| One setup item (three options) right, calculations wrong | 253 | computation difficulty |
| One compute item right, setup wrong | 67 | setup difficulty |

Each specific finding turns on a single item. There is also a contradiction: a student with both starting symbolic questions right can still be told they have a computation difficulty (3 cases).

**A limit no rule can remove:** "broad difficulty with a lucky setup guess" and "computation difficulty" produce identical responses with the current questions. Only more evidence can separate them.

## Proposal

**Now (rule A, no new questions):**
1. "Setup difficulty" also needs a second calculation success: a starting symbolic item or the symbolic follow-up.
2. "Computation difficulty" is withheld if both starting symbolic items were right.

Otherwise report "inconclusive".

**Next (rule B, one new question on the maths route):** ask a second setup item. "Computation difficulty" needs both right; otherwise report "all tested formats" if there are errors everywhere, else "inconclusive".

## Result on fresh holdout profiles

| Rule | Mean wrong specific, struggling profiles | Largest loss of correct findings | Meets pre-set criterion |
|---|---|---|---|
| Current | 26.4% | none | baseline |
| A | 23.2% | 2.0 points | **Yes** |
| B (A + second setup item) | 13.5% | 7.1 points | No |
| C (B + setup needs both wrong) | 12.5% | 11.8 points | No |
| W (format gap needs 0/3 academic) | 26.3% | 39.6 points | No |

Criterion, fixed before running: wrong findings fall, no profile loses more than 5 points of correct findings, and no legitimate scenario is newly lost.

## Improvements

- A passes all 24 holdout scenarios except the two "lucky setup" ones (current rules fail five).
- A lowers wrong findings for the original struggling profile from 33.5% to 28.4% (exact values; the earlier 32% was a 1,000-student sample).
- B would lower it to 10.7% and raise correct "broad" findings from 58.1% to 75.3%.

## Regressions and costs

- **A is a modest fix.** Most of the problem remains, because of the single setup item.
- A loses up to 2 points of correct computation findings (moderate computation profile).
- **B hurts real computation difficulty:** correct findings fall 36.2% → 29.0% and wrong ones rise 12.1% → 15.1% on the moderate profile; a student with one setup slip is moved to "broad".
- B also adds a question, which needs wording, translation review and new tests.
- C loses a third of correct setup findings. W loses most wording-gap findings. Neither is recommended.
- No rule helps the careless or tiring profiles much except W, at too high a price.

## Limitations

- **The holdout is fresh but not independent.** I wrote it, knowing the rules and candidates, and froze it before the first run. VISION and ULTRON have supplied no scenarios yet.
- Profile probabilities are invented. Rates compare rules with each other; they are not product accuracy.
- B and C assume the two setup answers are unrelated. If a student repeats the same misconception, the benefit shrinks: with fully copied answers B is no better than A.
- "Broad" for a computation-only profile is counted as wrong, though it is a vaguer claim than a wrong specific cause.
- The 5-point limit is a judgement call. A team that values fewer wrong labels over finding more computation cases could reasonably choose B after a real pilot.
- The holdout has now been seen. Any further rule tuning needs a new one.
