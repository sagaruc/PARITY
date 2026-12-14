import unittest
from engine import pilot_baseline, FORMATS
from app import Session

class PilotTests(unittest.TestCase):
    def test_balanced_position(self):
        groups=[pilot_baseline(i) for i in range(4)]
        for pos in range(8): self.assertEqual({g[pos].format for g in groups},set(FORMATS))
    def test_balanced_numbers(self):
        groups=[pilot_baseline(i) for i in range(4)]
        for block in (1,2):
            vals=[{q.expected for g in groups for q in g if q.id==f'b{block}_{fmt}'} for fmt in FORMATS]
            self.assertTrue(all(v==vals[0] and len(v)==4 for v in vals))
    def test_all_correct_flow(self):
        s=Session(0)
        for q in s.baseline: s.answer(q.id,q.expected)
        self.assertEqual(s.stage,'report'); self.assertEqual(s.start_practice()['stage'],'complete')
    def test_mixed_flow(self):
        s=Session(1)
        for q in s.baseline: s.answer(q.id,'0' if q.format=='academic' else q.expected)
        self.assertEqual(s.stage,'followup')
        for q in s.items.copy(): s.answer(q.id,'B' if q.id=='p_vocab' else q.expected)
        self.assertIn('cause uncertain',s.report['finding']); self.assertEqual(s.start_practice()['stage'],'practice')
        for q in s.items.copy(): s.answer(q.id,q.expected)
        self.assertEqual(s.practice['correct'],2); self.assertEqual(s.stage,'complete')
    def test_invalid_answer(self):
        s=Session(0);q=s.items[0]
        for value in ('','abc','1/0'):
            with self.assertRaises(ValueError):s.answer(q.id,value)
        with self.assertRaises(ValueError):s.answer('wrong','1')
        self.assertFalse(s.answers)
    def test_no_answer_leak(self): self.assertNotIn('expected',Session(0).view()['question'])
if __name__=='__main__':unittest.main()
