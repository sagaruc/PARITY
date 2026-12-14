import json, time, threading, unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
import app, engine, coach

class HardeningTests(unittest.TestCase):
    def setUp(self):
        with app.sessions_lock: app.sessions.clear()
        with app.coach_lock: app.coach_calls.clear()
        self.server=app.Server(('127.0.0.1',0),app.Handler)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url='http://127.0.0.1:'+str(self.server.server_address[1])
    def post(self,path,data=None,raw=None,headers=None):
        req=Request(self.url+path,data=raw if raw is not None else json.dumps(data).encode(),headers={'Content-Type':'application/json',**(headers or {})},method='POST')
        try:
            with urlopen(req,timeout=5) as r: return r.status,json.load(r)
        except HTTPError as e: return e.code,json.load(e)
    def test_valid_start_with_frontend_null_token(self):
        self.assertEqual(self.post('/api/start',{'group':0,'token':None})[0],200)
    def test_schema_rejects_extra_fields_and_wrong_types(self):
        for body in ({'group':0,'unexpected':1},{'group':True},{'group':[]},{'group':'0'},{'token':None},{'group':0,'__proto__':{}}):
            self.assertEqual(self.post('/api/start',body)[0],400)
    def test_duplicate_and_nonfinite_json(self):
        for raw in (b'{"group":0,"group":1}',b'{"group":NaN}',b'not-json',b'['*1500+b']'*1500):
            self.assertEqual(self.post('/api/start',raw=raw)[0],400)
    def test_wrong_content_type(self):
        self.assertEqual(self.post('/api/start',{'group':0},headers={'Content-Type':'text/plain'})[0],415)
    def test_foreign_origin_and_host(self):
        for headers in ({'Origin':'https://example.invalid'},{'Host':'example.invalid'},{'Sec-Fetch-Site':'cross-site'}):
            self.assertEqual(self.post('/api/start',{'group':0},headers=headers)[0],403)
    def test_same_origin(self):
        self.assertEqual(self.post('/api/start',{'group':0},headers={'Origin':self.url})[0],200)
    def test_security_headers(self):
        with urlopen(self.url,timeout=5) as r:
            content=r.read(); policy=r.headers['Content-Security-Policy']
            self.assertEqual(policy,app.page_csp(content)); self.assertIn("script-src 'sha256-",policy)
            self.assertNotIn("script-src 'unsafe-inline'",policy)
            self.assertEqual(r.headers['X-Frame-Options'],'DENY')
            self.assertEqual(r.headers['Cache-Control'],'no-store')
    def test_idle_session_expiration(self):
        _,state=self.post('/api/start',{'group':0}); token=state['token']
        app.sessions[token].last_seen=time.monotonic()-app.SESSION_TTL-1
        self.assertEqual(self.post('/api/answer',{'token':token,'id':'x','answer':'0'})[0],400)
        self.assertNotIn(token,app.sessions)
    def test_session_cap(self):
        with patch.object(app,'MAX_SESSIONS',1):
            self.assertEqual(self.post('/api/start',{'group':0})[0],200)
            self.assertEqual(self.post('/api/start',{'group':0})[0],503)
    def test_coach_limit_and_assessment_unchanged(self):
        _,state=self.post('/api/start',{'group':0}); token=state['token']
        for q in engine.pilot_baseline(0):
            status,state=self.post('/api/answer',{'token':token,'id':q.id,'answer':q.expected}); self.assertEqual(status,200)
        report=state['report']
        with patch('coach.available',return_value=True),patch('coach.explain',return_value='Example') as explain,patch.object(app,'COACH_SESSION_LIMIT',1):
            req={'token':token,'language':'English','consent':True}
            status,state=self.post('/api/coach',req); self.assertEqual(status,200); self.assertEqual(state['report'],report)
            self.assertEqual(self.post('/api/coach',req)[0],200) # cached response
            self.assertEqual(self.post('/api/coach',{**req,'language':'Hindi'})[0],429)
            self.assertEqual(explain.call_count,1)
    def test_global_limit(self):
        with patch.object(app,'COACH_GLOBAL_LIMIT',1):
            self.assertTrue(app.allow_coach(app.Session(0)))
            self.assertFalse(app.allow_coach(app.Session(1)))
    def test_fraction_instruction(self):
        guidance=coach.GUIDANCE[engine.COMPUTATION]
        self.assertIn('multiply the quantity by the numerator',guidance['English'])
        self.assertIn('अंश से गुणा',guidance['Hindi'])

if __name__=='__main__': unittest.main()
