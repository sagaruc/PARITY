"""Local web prototype. No third-party packages or API keys needed."""
import base64, copy, hashlib, json, logging, os, re, secrets, threading, time, webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import coach
import wording
from learning import LearningLab
from engine import pilot_baseline, route, followups, evaluate, retest, retest_summary, parse_number

ROOT = Path(__file__).resolve().parent
log = logging.getLogger('parity.app')

class Session:
    def __init__(self, group):
        self.group = group
        self.stage = 'baseline'
        self.baseline = pilot_baseline(group)
        self.items = self.baseline
        self.answers = {}
        self.base_answers = {}
        self.report = None
        self.practice = None
        self.coaching = None
        self.lab = None
        self.lock = threading.Lock()
        self.last_seen = time.monotonic()
        self.coach_attempts = deque()
    def view(self):
        n = len(self.answers)
        return {'stage':self.stage, 'group':self.group+1,'answered':n,'total':len(self.items),
                'question':self.items[n].public() if n<len(self.items) and self.stage in ('baseline','followup','practice') else None,
                'report':self.report,'practice':self.practice, 'can_practice': self.stage=='report' and bool(retest(self.report['finding'])),
                'guidance':coach.builtin(self.report) if self.report else None,
                'ai_available':coach.available(), 'coaching':self.coaching,
                'lab': self.lab.view() if self.lab else None}
    def finish_report(self, probe):
        self.report = evaluate(self.baseline,self.base_answers,probe,self.group)
        self.report['summary'] = wording.summarise(self.report)
        self.stage='report'; self.items=[]; self.answers={}
    def answer(self, id, value):
        if self.stage not in ('baseline','followup','practice') or len(self.answers)>=len(self.items):
            raise ValueError('No current question')
        q=self.items[len(self.answers)]
        if id!=q.id or not isinstance(value,str) or not value.strip() or len(value)>80:
            raise ValueError('Enter a valid response to the current question')
        if q.choices and value.upper().strip() not in q.choices:
            raise ValueError('Select one of the options')
        if not q.choices:
            try: parse_number(value)
            except (ValueError,ZeroDivisionError): raise ValueError('Enter a number, such as 30 or 30.5')
        self.answers[id]=value
        if len(self.answers)==len(self.items):
            if self.stage=='baseline':
                self.base_answers=self.answers.copy()
                self.items=followups(route(self.baseline,self.base_answers),self.group); self.answers={}
                if self.items: self.stage='followup'
                else: self.finish_report({})
            elif self.stage=='followup': self.finish_report(self.answers)
            else:
                self.practice=retest_summary(self.items,self.answers)
                self.stage='complete'; self.items=[]; self.answers={}
        return self.view()
    def request_coaching(self, language, consent):
        if self.stage not in ('report','complete') or not self.report:
            raise ValueError('Complete the assessment first')
        if consent is not True or language not in ('English','Hindi'):
            raise ValueError('Choose a language and consent to the optional AI request')
        if self.coaching and self.coaching['language']==language and self.coaching['status']=='generated':
            return self.view()
        try:
            # A copy: nothing the coach does can alter the stored assessment.
            text=coach.explain(copy.deepcopy(self.report),language)
            self.coaching={'language':language,'text':text,'status':'generated'}
        except coach.CoachError as e:
            self._fallback(language,e.category)  # already logged by coach
        except Exception as e:
            # Type only: an unexpected exception message could contain sensitive values.
            log.error('Unexpected coaching error: %s', type(e).__name__)
            self._fallback(language,'internal')
        return self.view()
    def _fallback(self, language, category):
        self.coaching={'language':language,'text':coach.builtin(self.report)[language],'status':'fallback',
                       'reason':coach.FAILURES[category]}
    def start_lab(self, topic, language, level=0):
        if self.stage not in ('report','complete','lab') or not self.report:
            raise ValueError('Complete the assessment first')
        self.lab=LearningLab(topic,language,level); self.stage='lab'
        return self.view()
    def lab_answer(self,id,value):
        if self.stage!='lab' or not self.lab: raise ValueError('Start the learning lab first')
        self.lab.answer(id,value); return self.view()
    def lab_next(self):
        if self.stage!='lab' or not self.lab: raise ValueError('Start the learning lab first')
        self.lab.advance(); return self.view()
    def close_lab(self):
        if self.stage!='lab': raise ValueError('No learning lab open')
        self.lab=None; self.stage='complete' if self.practice is not None else 'report'
        return self.view()
    def start_practice(self):
        if self.stage!='report': raise ValueError('Complete the assessment first')
        self.items=retest(self.report['finding']); self.answers={}
        self.stage='practice' if self.items else 'complete'
        return self.view()

# The packaged server is intentionally local-only. Public hosting needs a separate review.
SESSION_TTL = 30 * 60
MAX_SESSIONS = 200
COACH_SESSION_LIMIT = 6
COACH_GLOBAL_LIMIT = 20
sessions = {}; sessions_lock = threading.Lock()
coach_calls = deque(); coach_lock = threading.Lock()
SCHEMAS = {
    '/api/start': ({'group': int}, {'token': (str, type(None))}),
    '/api/answer': ({'token': str, 'id': str, 'answer': str}, {}),
    '/api/practice': ({'token': str}, {}),
    '/api/lab/start': ({'token': str, 'topic': str, 'language': str}, {'level': int}),
    '/api/lab/answer': ({'token': str, 'id': str, 'answer': str}, {}),
    '/api/lab/next': ({'token': str}, {}),
    '/api/lab/close': ({'token': str}, {}),
    '/api/coach': ({'token': str, 'language': str, 'consent': bool}, {}),
}

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON property')
        result[key] = value
    return result

def invalid_constant(value):
    raise ValueError('Invalid JSON number')

def validate_payload(path, data):
    required, optional = SCHEMAS[path]
    if type(data) is not dict or not required.keys() <= data.keys() or data.keys() - (required.keys() | optional.keys()):
        raise ValueError('Invalid request fields')
    for key, value in data.items():
        allowed = (required | optional)[key]
        if type(value) not in (allowed if isinstance(allowed, tuple) else (allowed,)):
            raise ValueError('Invalid request field type')
        if isinstance(value, str) and len(value) > 80:
            raise ValueError('Request field too long')

def purge_sessions(now):
    # Caller holds sessions_lock. Never expire a session that is handling a request.
    for token, session in list(sessions.items()):
        if now - session.last_seen >= SESSION_TTL and not session.lock.locked():
            del sessions[token]

def allow_coach(session):
    now = time.monotonic()
    with coach_lock:
        for queue, interval in ((session.coach_attempts, 600), (coach_calls, 60)):
            while queue and now - queue[0] >= interval:
                queue.popleft()
        if len(session.coach_attempts) >= COACH_SESSION_LIMIT or len(coach_calls) >= COACH_GLOBAL_LIMIT:
            return False
        session.coach_attempts.append(now); coach_calls.append(now)
        return True

def page_csp(html):
    # Existing scripts are inline; allow only their exact SHA-256 hashes.
    hashes = ['\'sha256-' + base64.b64encode(hashlib.sha256(script.replace(b'\r\n', b'\n').replace(b'\r', b'\n')).digest()).decode() + '\''
              for script in re.findall(rb'<script>(.*?)</script>', html, re.S)]
    return ("default-src 'none'; script-src " + (' '.join(hashes) or "'none'") +
            "; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; "
            "font-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'")

class Handler(BaseHTTPRequestHandler):
    timeout = 10
    def log_message(self, format, *args):
        # Do not record user-controlled paths, request bodies or session tokens.
        return
    def local_request(self):
        port = self.server.server_address[1]
        allowed = {f'127.0.0.1:{port}', f'localhost:{port}'}
        host = self.headers.get('Host')
        origin = self.headers.get('Origin')
        return (host in allowed and (origin is None or origin == 'http://' + host)
                and self.headers.get('Sec-Fetch-Site') != 'cross-site')
    def reply(self, status, body, content_type='application/json; charset=utf-8'):
        if not isinstance(body,bytes): body=json.dumps(body,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',content_type); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY'); self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        if content_type.startswith('text/html'): self.send_header('Content-Security-Policy',page_csp(body))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if not self.local_request(): self.reply(403,{'error':'Local requests only'}); return
        if self.path=='/': self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        else: self.reply(404,{'error':'Not found'})
    def do_POST(self):
        if not self.local_request(): self.reply(403,{'error':'Local requests only'}); return
        if self.path not in SCHEMAS: self.reply(404,{'error':'Not found'}); return
        try:
            if self.headers.get_content_type() != 'application/json':
                self.reply(415,{'error':'Use application/json'}); return
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
                raise ValueError('Invalid request framing')
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096: raise ValueError('Invalid request size')
            raw=self.rfile.read(size)
            if len(raw)!=size: raise ValueError('Incomplete request')
            try: data=json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)
            except (ValueError, UnicodeError, RecursionError): raise ValueError('Invalid JSON') from None
            validate_payload(self.path,data)
            now=time.monotonic()
            with sessions_lock:
                purge_sessions(now)
                if self.path=='/api/start':
                    if len(sessions)>=MAX_SESSIONS:
                        self.reply(503,{'error':'Too many active sessions. Try again later.'}); return
                    s=Session(data['group']); token=secrets.token_urlsafe(24)
                    sessions[token]=s
                else:
                    token=data['token']; s=sessions.get(token)
                    if not s: raise ValueError('Session expired or missing. Start a new assessment.')
                    s.last_seen=now
            if self.path=='/api/start': self.reply(200,{'token':token,**s.view()}); return
            with s.lock:
                if self.path=='/api/answer': result=s.answer(data['id'],data['answer'])
                elif self.path=='/api/practice': result=s.start_practice()
                elif self.path=='/api/lab/start': result=s.start_lab(data['topic'],data['language'],data.get('level',0))
                elif self.path=='/api/lab/answer': result=s.lab_answer(data['id'],data['answer'])
                elif self.path=='/api/lab/next': result=s.lab_next()
                elif self.path=='/api/lab/close': result=s.close_lab()
                elif self.path=='/api/coach':
                    if s.stage in ('report','complete') and data['consent'] is True and data['language'] in ('English','Hindi') and coach.available():
                        cached=s.coaching and s.coaching['language']==data['language'] and s.coaching['status']=='generated'
                        if not cached and not allow_coach(s):
                            self.reply(429,{'error':'AI request limit reached. Use the built-in examples for now.'}); return
                    result=s.request_coaching(data['language'],data['consent'])
                s.last_seen=time.monotonic()
            self.reply(200,result)
        except ValueError as e: self.reply(400,{'error':str(e)})
        except TimeoutError: self.reply(408,{'error':'Request timed out'})
        except (BrokenPipeError, ConnectionResetError): return
        except Exception as e:
            log.error('Unexpected request failure: %s',type(e).__name__)
            self.reply(500,{'error':'Unexpected server error. Try again.'})

class Server(ThreadingHTTPServer):
    # On Windows, address reuse lets a second copy silently share the port, so an
    # old version left running could answer the browser. Refuse instead.
    allow_reuse_address = os.name != 'nt'

def main():
    import sys, getpass
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    if '--ai' in sys.argv and not coach.available():
        key=getpass.getpass('Enter your Groq API key (hidden; not saved): ').strip()
        if key:
            if coach.key_problem(key): print('Warning: that '+coach.key_problem(key)+'.')
            os.environ['GROQ_API_KEY']=key
    try: server=Server(('127.0.0.1',8765),Handler)
    except OSError:
        sys.exit('Port 8765 is already in use. Close the other PARITY window (Ctrl+C) and run this again.')
    print('PARITY is running at http://127.0.0.1:8765 — keep this window open. Press Ctrl+C to stop.',flush=True)
    threading.Timer(0.5,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
