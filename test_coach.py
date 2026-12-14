import unittest
from unittest.mock import patch, MagicMock
import json
from app import Session
import coach

class CoachTests(unittest.TestCase):
    def completed(self):
        s=Session(0)
        for q in s.baseline:s.answer(q.id,q.expected)
        return s
    def test_consent_required(self):
        s=self.completed()
        with self.assertRaises(ValueError):s.request_coaching('Hindi',False)
    def test_unfinished(self):
        with self.assertRaises(ValueError):Session(0).request_coaching('English',True)
    def test_fallback_preserves_report(self):
        s=self.completed(); old=s.report.copy()
        with patch('coach.explain',side_effect=RuntimeError):v=s.request_coaching('Hindi',True)
        self.assertEqual(v['coaching']['status'],'fallback');self.assertEqual(s.report,old)
    def test_ai_output_not_scoring(self):
        s=self.completed();old=s.report.copy()
        with patch('coach.explain',return_value='Example explanation'):
            v=s.request_coaching('English',True)
        self.assertEqual(v['coaching']['text'],'Example explanation');self.assertEqual(s.report,old)
    def test_payload_minimal(self):
        s=self.completed(); response=MagicMock(); response.__enter__.return_value.read.return_value=json.dumps({'choices':[{'message':{'content':'Example'}}]}).encode()
        with patch.dict('os.environ',{'GROQ_API_KEY':'test-key'}),patch('coach.urlopen',return_value=response) as u:
            self.assertEqual(coach.explain(s.report,'English'),'Example')
        data=json.loads(u.call_args.args[0].data); user=json.loads(data['messages'][1]['content'])
        self.assertEqual(set(user),{'language','practice_guidance'})
    def test_inconclusive_practice(self):
        s=Session(0)
        for q in s.baseline:s.answer(q.id,'0' if q.format in ('hindi','symbolic') and q.id.startswith('b1') else q.expected)
        for q in s.items.copy():s.answer(q.id,q.expected)
        self.assertEqual(s.report['finding'],'inconclusive');self.assertTrue(s.view()['can_practice'])
        self.assertEqual(s.start_practice()['stage'],'practice')
        for q in s.items.copy():s.answer(q.id,q.expected)
        self.assertEqual(s.practice['correct'],2)

if __name__=='__main__':unittest.main()
