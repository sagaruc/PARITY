"""Tests for the benchmark itself, including proof that it can fail."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

import adapter  # noqa: E402
import loader  # noqa: E402
import run  # noqa: E402
import spec  # noqa: E402
from profiles import PROFILES, simulate  # noqa: E402

ENGINE_DIR = BENCH.parent


def quiet(argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return run.main(argv)


class OracleTests(unittest.TestCase):
    def test_oracle_has_no_production_imports(self):
        source = (BENCH / 'spec.py').read_text(encoding='utf-8')
        self.assertNotRegex(source, r'(?m)^\s*(from|import)\s+(engine|app|coach|learning)\b')

    def test_engine_conforms(self):
        result = run.conformance(adapter.Engine(ENGINE_DIR))
        self.assertEqual(result['failed'], 0, result['examples'][:3])


class MutationTests(unittest.TestCase):
    """A benchmark that cannot fail proves nothing."""

    def setUp(self):
        self.engine = adapter.Engine(ENGINE_DIR)

    def test_detects_over_claiming(self):
        original = self.engine.module.evaluate

        def eager(*args):
            report = original(*args)
            if report['finding'] == 'inconclusive':
                report['finding'] = spec.FINDINGS['WORDING']
            return report

        with patch.object(self.engine.module, 'evaluate', eager):
            self.assertGreater(run.conformance(self.engine)['failed'], 0)
            results = run.run_scenarios(self.engine, loader.load_directory(BENCH / 'scenarios'))
        self.assertTrue(any(r['false_positive'] for r in results))

    def test_detects_wrong_answer_key(self):
        with patch.object(self.engine.module.Item, 'correct', lambda item, answer: True):
            _, defects = self.engine.run(0, {f: (False, False) for f in spec.FORMATS},
                                         dict.fromkeys(spec.FOLLOWUP_ROLES, False))
        self.assertTrue(defects)

    def test_unrecognised_question_is_an_error_not_a_pass(self):
        item = self.engine.module.Item('x', 'simple', 'Something new?', '1')
        with self.assertRaises(adapter.BenchmarkError):
            adapter.independent_key(item)


class ProfileTests(unittest.TestCase):
    def test_seeded_and_reproducible(self):
        presented = adapter.Engine(ENGINE_DIR).presented_roles(0)
        draw = lambda seed: [simulate('careless', seed, t, presented) for t in range(40)]
        self.assertEqual(draw(1), draw(1))
        self.assertNotEqual(draw(1), draw(2))

    def test_supported_codes_exist(self):
        for profile in PROFILES.values():
            self.assertLessEqual(profile['supported'], set(spec.FINDINGS))

    def test_classification(self):
        self.assertEqual(run.classify('INCONCLUSIVE', set()), 'abstained')
        self.assertEqual(run.classify('WORDING', {'SETUP'}), 'false_positive')
        self.assertEqual(run.classify('NONE_OBSERVED', {'BROAD'}), 'missed')
        self.assertEqual(run.classify('SETUP', {'SETUP'}), 'supported')


class ScenarioTests(unittest.TestCase):
    def write(self, directory, **changes):
        scenario = {'id': 'a', 'basis': 'independent_judgement', 'group': 0, 'expected': 'WORDING',
                    'baseline': {f: '11' for f in spec.FORMATS}}
        data = {'schema': loader.SCHEMA, 'synthetic': True, 'source': 'ULTRON', 'scenarios': [scenario]}
        for key, value in changes.items():
            (data if key in data else scenario)[key] = value
        path = Path(directory) / 's.json'
        path.write_text(json.dumps(data), encoding='utf-8')
        return path

    def test_invalid_files_rejected(self):
        bad = ({'synthetic': False}, {'schema': 'x'}, {'source': '=cmd'}, {'id': '=1+1'},
               {'expected': 'DYSCALCULIA'}, {'expected': []}, {'basis': 'vibes'}, {'group': True},
               {'baseline': {'academic': '11'}}, {'followups': {'vocab': 2}}, {'surprise': 1})
        with tempfile.TemporaryDirectory() as tmp:
            for change in bad:
                with self.subTest(change=change), self.assertRaises(loader.ScenarioError):
                    loader.load_file(self.write(tmp, **change))

    def test_judgement_mismatch_is_disagreement_not_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = run.run_scenarios(adapter.Engine(ENGINE_DIR), loader.load_file(self.write(tmp)))
        self.assertEqual(results[0]['status'], 'disagreement')

    def test_missing_followup_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, baseline={f: '00' for f in spec.FORMATS})
            results = run.run_scenarios(adapter.Engine(ENGINE_DIR), loader.load_file(path))
        self.assertEqual(results[0]['status'], 'error')


class ExportTests(unittest.TestCase):
    def test_exports_are_labelled_and_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = []
            for name in ('one', 'two'):
                out = Path(tmp) / name
                self.assertEqual(quiet(['--seed', '7', '--trials', '20', '--out', str(out)]), 0)
                outputs.append({p.name: p.read_bytes() for p in out.iterdir()})
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(set(outputs[0]), {'results.json', 'report.md', 'synthetic_trials.csv',
                                           'scenario_results.csv'})
        for name, content in outputs[0].items():
            self.assertIn(b'SYNTHETIC', content, name)

    def test_exit_code_for_bad_scenario_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'bad.json').write_text('{', encoding='utf-8')
            self.assertEqual(quiet(['--scenarios', tmp, '--out', tmp + '/out', '--trials', '1']), 2)


if __name__ == '__main__':
    unittest.main()
