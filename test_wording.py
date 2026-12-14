"""Student-facing wording: observations kept separate from interpretation; findings unchanged."""
import itertools
import unittest

import engine
import wording
from app import Session
from engine import BROAD_DIFFICULTY, COMPUTATION, INCONCLUSIVE, NO_DIFFICULTY, SETUP
from test_regression import complete, wrong


class WordingTests(unittest.TestCase):
    def test_every_pattern_has_a_summary_that_leaves_the_finding_alone(self):
        items = engine.pilot_baseline(0)
        seen = set()
        for bits in itertools.product((False, True), repeat=8):
            answers = {q.id: q.expected if ok else wrong(q) for q, ok in zip(items, bits)}
            probes = engine.followups(engine.route(items, answers), 0)
            for values in itertools.product((False, True), repeat=len(probes)):
                extra = {q.id: q.expected if ok else wrong(q) for q, ok in zip(probes, values)}
                report = engine.evaluate(items, answers, extra, 0)
                before = report['finding']
                summary = wording.summarise(report)
                self.assertEqual(report['finding'], before)
                self.assertTrue(all(summary.values()))
                seen.add(before)
        self.assertEqual(seen, set(wording.TEXT))

    def test_titles_do_not_name_a_difficulty_or_barrier(self):
        for title, _, _ in wording.TEXT.values():
            self.assertNotRegex(title.lower(), 'difficult|barrier|disorder|weak|diagnos')

    def test_interpretations_are_marked_unconfirmed(self):
        for finding, (_, reading, _) in wording.TEXT.items():
            if finding not in (NO_DIFFICULTY, BROAD_DIFFICULTY, INCONCLUSIVE):
                self.assertIn('not confirmed', reading)

    def test_single_setup_answer_is_disclosed(self):
        report = complete(Session(0), lambda q: q.expected if q.id == 'p_setup' else wrong(q)).report
        self.assertEqual(report['finding'], COMPUTATION)
        self.assertIn('one correct answer to a three-choice question', report['summary']['basis'])
        self.assertIn('Setting-up question (three choices): correct.', report['summary']['observed'])
        self.assertIn('one missed three-choice question', wording.TEXT[SETUP][2])


if __name__ == '__main__':
    unittest.main()
