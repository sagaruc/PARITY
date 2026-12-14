"""Checks on the candidate-rule study."""
import itertools
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / 'evidence_study'), str(BENCH)]

import spec  # noqa: E402
import study  # noqa: E402
from adapter import Engine  # noqa: E402
from candidates import RULES  # noqa: E402
from profiles import PROFILES, simulate  # noqa: E402


def patterns():
    for bits in itertools.product((False, True), repeat=8):
        baseline = {f: (bits[2 * i], bits[2 * i + 1]) for i, f in enumerate(spec.FORMATS)}
        roles = spec.required_followups(baseline)
        roles += ('setup_2',) if 'setup' in roles else ()
        for values in itertools.product((False, True), repeat=len(roles)):
            yield baseline, dict(zip(roles, values))


class CandidateTests(unittest.TestCase):
    def test_candidates_never_invent_a_narrower_finding(self):
        allowed = {'INCONCLUSIVE', 'BROAD'}
        for baseline, followups in patterns():
            now = RULES['current'](baseline, followups)
            for name, rule in RULES.items():
                new = rule(baseline, followups)
                self.assertTrue(new == now or new in allowed, (name, now, new))

    def test_computation_contradiction_removed(self):
        for baseline, followups in patterns():
            if all(baseline['symbolic']):
                self.assertNotEqual(RULES['A_corroborate'](baseline, followups), 'COMPUTATION')

    def test_studied_rules_match_the_oracle_versions(self):
        for baseline, followups in patterns():
            self.assertEqual(RULES['current'](baseline, followups),
                             spec.expected_finding_v1(baseline, followups))
            # What was adopted is exactly what was evaluated.
            self.assertEqual(RULES['A_corroborate'](baseline, followups),
                             spec.expected_finding(baseline, followups))


class ExactRateTests(unittest.TestCase):
    def test_exact_rates_agree_with_seeded_simulation(self):
        engine = Engine(BENCH.parent)
        groups = [engine.presented_roles(g) for g in range(4)]
        for name in ('broad_difficulty', 'fatigued'):
            exact = study.exact_outcomes(PROFILES[name], groups, RULES['A_corroborate'])
            hits = 0
            for trial in range(4000):
                finding = spec.expected_finding(*simulate(name, 5, trial, groups[trial % 4]))
                hits += study.classify(finding, PROFILES[name]['supported']) == 'false_positive'
            self.assertAlmostEqual(hits / 4000, exact['false_positive'], delta=0.025)
            self.assertAlmostEqual(sum(exact.values()), 1, delta=0.001)


if __name__ == '__main__':
    unittest.main()
