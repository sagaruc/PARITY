import copy, re, unittest
from fractions import Fraction
from learning import BANK, LearningLab, TOPICS
from engine import pilot_baseline, FORMATS
from app import Session
from test_regression import complete, wrong

class LearningTests(unittest.TestCase):
    def test_bank_size_and_unique_ids(self):
        self.assertEqual(len(BANK),54)
        self.assertEqual(len({q.id for q in BANK}),54)
        for t in TOPICS:
            for l in range(3):
                self.assertEqual(sum(q.topic==t and q.level==l for q in BANK),6)
    def test_bank_answers_independently_from_question_text(self):
        for q in BANK:
            with self.subTest(id=q.id):
                nums=list(map(int,re.findall(r'\d+',q.english)))
                hi_nums=list(map(int,re.findall(r'\d+',q.hindi)))
                self.assertEqual(nums,hi_nums[::-1] if q.topic=='percentages' else hi_nums)
                if q.topic=='percentages':
                    p,n=nums; expected=Fraction(p*n,100)
                elif q.topic=='ratios':
                    a,b,n=nums; expected=Fraction(n*a,a+b) if q.level==2 else Fraction(n*b,a)
                else:
                    if q.level==0: add,rhs=nums; expected=Fraction(rhs-add)
                    elif q.level==1: coef,rhs=nums; expected=Fraction(rhs,coef)
                    else: coef,add,rhs=nums; expected=Fraction(rhs-add,coef)
                self.assertEqual(q.expected,expected)
    def test_levels_increase_and_decrease(self):
        lab=LearningLab('algebra','Hindi')
        for expected_level in (0,1):
            q=lab.current; lab.answer(q.id,str(q.expected)); self.assertEqual(lab.level,expected_level); lab.advance()
        q=lab.current;lab.answer(q.id,'0'); self.assertEqual(lab.level,0)
    def test_all_sessions_complete_without_repetition(self):
        from itertools import product
        for topic,level,pattern in product(TOPICS,range(3),product((False,True),repeat=6)):
            lab=LearningLab(topic,'English',level)
            for i,right in enumerate(pattern):
                q=lab.current;lab.answer(q.id,str(q.expected) if right else '0')
                if i<5:lab.advance()
            self.assertTrue(lab.view()['complete'])
            self.assertEqual(len({x['id'] for x in lab.history}),6)
            self.assertEqual(lab.view()['correct'],sum(pattern))
    def test_no_answer_before_submission(self):
        lab=LearningLab('ratios','Hindi')
        self.assertNotIn('expected',lab.view()['question']);self.assertIsNone(lab.view()['feedback'])
        with self.assertRaises(ValueError): lab.answer('wrong','1')
        with self.assertRaises(ValueError): lab.advance()
    def test_bad_parameters(self):
        for args in [('bad','English',0),('algebra','bad',0),('algebra','English',True)]:
            with self.assertRaises(ValueError):LearningLab(*args)
    def test_report_unchanged_after_lab(self):
        s=complete(Session(0),wrong); report=copy.deepcopy(s.report)
        s.start_lab('ratios','English',1)
        for i in range(6):
            q=s.lab.current;s.lab_answer(q.id,str(q.expected))
            if i<5:s.lab_next()
        s.close_lab();self.assertEqual(s.report,report);self.assertEqual(s.stage,'report')
    def test_lab_requires_assessment(self):
        with self.assertRaises(ValueError):Session(0).start_lab('ratios','English')
    def test_integrity_report_fields(self):
        s=complete(Session(0),wrong)
        for e in s.report['evidence']:
            self.assertIn('expected',e);self.assertIn(e['phase'],('baseline','followup'))
            self.assertEqual(e['integrity']['review'],'Human review pending')
    def test_baseline_number_and_family(self):
        for group in range(4):
            for q in pilot_baseline(group):
                self.assertEqual(Fraction(q.rate*q.base,100),Fraction(q.expected))
                self.assertEqual(q.family,f'percentage-of-{q.rate}')
                self.assertNotIn('expected',q.public())

class LabHttpTests(unittest.TestCase):
    def test_new_http_endpoints(self):
        import json, threading
        from urllib.request import Request, urlopen
        from unittest.mock import patch
        import app, engine
        with patch.object(app.Handler, 'log_message', lambda *a: None):
            server=app.Server(('127.0.0.1',0),app.Handler)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                root=f'http://127.0.0.1:{server.server_address[1]}'
                def post(path, data):
                    req=Request(root+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'},method='POST')
                    with urlopen(req,timeout=5) as r:return json.load(r)
                state=post('/api/start',{'group':0}); token=state['token']
                for q in engine.pilot_baseline(0):
                    state=post('/api/answer',{'token':token,'id':q.id,'answer':q.expected})
                report=state['report']
                state=post('/api/lab/start',{'token':token,'topic':'ratios','language':'Hindi','level':1})
                lab=LearningLab('ratios','Hindi',1)
                for i in range(6):
                    q=lab.current; self.assertEqual(q.id,state['lab']['question']['id'])
                    state=post('/api/lab/answer',{'token':token,'id':q.id,'answer':str(q.expected)})
                    lab.answer(q.id,str(q.expected));self.assertTrue(state['lab']['feedback']['correct'])
                    if i<5:
                        state=post('/api/lab/next',{'token':token});lab.advance()
                self.assertTrue(state['lab']['complete'])
                state=post('/api/lab/close',{'token':token});self.assertEqual(state['report'],report)
            finally:
                server.shutdown();server.server_close()

if __name__=='__main__': unittest.main()
