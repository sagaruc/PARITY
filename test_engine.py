import unittest
from engine import baseline, route, followups, evaluate, retest, retest_summary, FORMAT_GAP, WORDING_SIGNAL

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.items = baseline()
        self.right = {q.id: q.expected for q in self.items}

    def test_all_correct(self):
        self.assertEqual(evaluate(self.items, self.right)['finding'], 'no difficulty observed on this sample')

    def test_format_pattern(self):
        a = {q.id: '0' if q.format == 'academic' else q.expected for q in self.items}
        self.assertEqual(route(self.items, a), 'format_followup')
        r = evaluate(self.items, a, {'p_academic':'0','p_simple':'130','p_vocab':'B'})
        self.assertEqual(r['finding'], 'possible academic-English wording barrier')
        self.assertEqual(len(r['evidence']), 11)
        qs = retest(r['finding'])
        self.assertEqual(retest_summary(qs, {q.id:q.expected for q in qs})['correct'], 2)

    def test_conflicting_evidence(self):
        a = {q.id: '0' if q.format == 'academic' else q.expected for q in self.items}
        self.assertEqual(evaluate(self.items,a,{'p_academic':'110','p_simple':'130','p_vocab':'A'})['finding'], FORMAT_GAP)

    def test_setup_pattern(self):
        a = {q.id:'0' for q in self.items}
        self.assertEqual(evaluate(self.items,a,{'p_setup':'B','p_compute':'70','p_symbolic':'70'})['finding'], 'possible percentage-setup difficulty')

    def test_computation_pattern(self):
        a = {q.id:'0' for q in self.items}
        self.assertEqual(evaluate(self.items,a,{'p_setup':'A','p_compute':'0','p_symbolic':'0'})['finding'], 'possible computation difficulty')

    def test_missing(self):
        with self.assertRaises(ValueError):
            route(self.items,{})

    def test_public_no_answers(self):
        self.assertTrue(all('expected' not in q.public() for q in self.items))
        self.assertEqual(len({q.id for q in self.items}), 8)

    def test_mixed(self):
        a = self.right.copy()
        a[self.items[0].id] = '0'
        self.assertEqual(evaluate(self.items,a,{'p_academic':'110','p_simple':'130','p_vocab':'A'})['finding'], 'inconclusive')

    def test_user_mixed_followup(self):
        a = {q.id: '0' if q.format == 'academic' else q.expected for q in self.items}
        r = evaluate(self.items, a, {'p_academic':'110','p_simple':'130','p_vocab':'B'})
        self.assertEqual(r['finding'], FORMAT_GAP)
        self.assertEqual(r['combined_math_scores']['academic'], {'correct':1,'total':3})
        self.assertEqual(r['vocabulary'], {'correct':0,'total':1})
        self.assertTrue(any('counterevidence' in x for x in r['observations']))
        self.assertEqual(len(retest(r['finding'])), 2)

    def test_partial_baseline_gap(self):
        a = self.right.copy()
        a['b1_academic'] = '0'
        self.assertEqual(route(self.items, a), 'format_followup')
        r = evaluate(self.items, a, {'p_academic':'0','p_simple':'130','p_vocab':'B'})
        self.assertEqual(r['finding'], FORMAT_GAP)

    def test_vocab_alone_not_diagnostic(self):
        a = self.right.copy()
        a['b1_academic'] = '0'
        r = evaluate(self.items, a, {'p_academic':'110','p_simple':'130','p_vocab':'B'})
        self.assertEqual(r['finding'], 'inconclusive')

    def test_weak_comparison_not_format_gap(self):
        a = self.right.copy()
        for key in ('b1_academic','b2_academic','b1_hindi','b1_symbolic'):
            a[key] = '0'
        r = evaluate(self.items, a, {'p_academic':'0','p_simple':'130','p_vocab':'B'})
        self.assertEqual(r['finding'], 'inconclusive')

    def test_vocab_correct_with_consistent_gap(self):
        a = {q.id:'0' if q.format == 'academic' else q.expected for q in self.items}
        r = evaluate(self.items, a, {'p_academic':'0','p_simple':'130','p_vocab':'A'})
        self.assertEqual(r['finding'], FORMAT_GAP)

if __name__ == '__main__':
    unittest.main()
