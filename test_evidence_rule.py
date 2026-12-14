"""Evidence rule A: a maths-specific finding must not rest on a single calculation item."""
import itertools
import unittest

import engine
from app import Session
from engine import COMPUTATION, INCONCLUSIVE, SETUP
from test_regression import complete, wrong


def run(correct_ids, group=0):
    """Complete a session answering exactly `correct_ids` correctly."""
    return complete(Session(group), lambda q: q.expected if q.id in correct_ids else wrong(q)).report


class SetupEvidenceTests(unittest.TestCase):
    def test_one_lucky_calculation_is_not_enough(self):
        for group in range(4):
            report = run({'p_compute'}, group)
            self.assertEqual(report['finding'], INCONCLUSIVE)
            self.assertTrue(any('Only one calculation answer' in o for o in report['observations']))

    def test_second_calculation_success_restores_the_finding(self):
        for extra in ('p_symbolic', 'b1_symbolic', 'b2_symbolic'):
            with self.subTest(extra=extra):
                self.assertEqual(run({'p_compute', extra})['finding'], SETUP)


class ComputationEvidenceTests(unittest.TestCase):
    def test_conflicting_start_withholds_the_finding(self):
        for group in range(4):
            report = run({'b1_symbolic', 'b2_symbolic', 'p_setup'}, group)
            self.assertEqual(report['finding'], INCONCLUSIVE)
            self.assertTrue(any('evidence conflicts' in o for o in report['observations']))

    def test_one_starting_success_still_allows_the_finding(self):
        for correct in ({'p_setup'}, {'p_setup', 'b1_symbolic'}, {'p_setup', 'b2_symbolic'}):
            self.assertEqual(run(correct)['finding'], COMPUTATION)


class AllPatternsTests(unittest.TestCase):
    def test_no_specific_maths_finding_without_the_evidence(self):
        items = engine.pilot_baseline(0)
        for bits in itertools.product((False, True), repeat=8):
            answers = {q.id: q.expected if ok else wrong(q) for q, ok in zip(items, bits)}
            if engine.route(items, answers) != 'math_followup':
                continue
            symbolic = sum(ok for q, ok in zip(items, bits) if q.format == 'symbolic')
            probes = engine.followups('math_followup', 0)
            for values in itertools.product((False, True), repeat=3):
                extra = {q.id: q.expected if ok else wrong(q) for q, ok in zip(probes, values)}
                finding = engine.evaluate(items, answers, extra, 0)['finding']
                if finding == SETUP:
                    self.assertTrue(symbolic > 0 or values[2])
                if finding == COMPUTATION:
                    self.assertLess(symbolic, 2)


if __name__ == '__main__':
    unittest.main()
