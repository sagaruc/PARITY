"""v0.5 regression tests. No test contacts the real Groq service."""
import copy
import io
import itertools
import json
import re
import threading
import unittest
from http.client import IncompleteRead
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import app
import coach
import engine
from engine import (BROAD_DIFFICULTY, COMPUTATION, FORMAT_GAP, FORMATS, INCONCLUSIVE,
                    NO_DIFFICULTY, SETUP, WORDING_SIGNAL)

FINDINGS = (NO_DIFFICULTY, FORMAT_GAP, WORDING_SIGNAL, SETUP, COMPUTATION, BROAD_DIFFICULTY, INCONCLUSIVE)
KEY = 'gsk_TESTSECRET1234567890abcdef'
HINDI_REPLY = 'प्रतिशत का मतलब है सौ में से। 60 का 20% = 12 होता है। अब आप 40 का 10% निकालिए।'
REPORT = {'finding': INCONCLUSIVE, 'support': 'Practise percentages.'}


def wrong(q):
    if q.choices:
        return next(c for c in q.choices if c != q.expected)
    return '0'


def complete(session, answer):
    """Answer the current assessment until the report; `answer(q)` supplies each value."""
    while session.stage in ('baseline', 'followup'):
        q = session.items[len(session.answers)]
        session.answer(q.id, answer(q))
    return session


def reply(content, finish='stop'):
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(
        {'choices': [{'message': {'content': content}, 'finish_reason': finish}]}).encode()
    return response


def http_error(status, body):
    return HTTPError(coach.URL, status, 'error', {}, io.BytesIO(body.encode()))


def groq_error(status, code, message):
    return http_error(status, json.dumps({'error': {'code': code, 'message': message}}))


class AllIncorrectTests(unittest.TestCase):
    def test_every_group_reports_broad_difficulty(self):
        for group in range(4):
            with self.subTest(group=group):
                report = complete(app.Session(group), wrong).report
                self.assertEqual(report['finding'], BROAD_DIFFICULTY)
                self.assertIn('uncertain', report['finding'])
                self.assertIn('uncertain', report['support'])
                self.assertIn('foundational percentage', report['support'])
                self.assertIn('all four tested formats', report['support'])
                for fmt in FORMATS:
                    self.assertEqual(report['combined_math_scores'][fmt]['correct'], 0)
                self.assertTrue(any('every format' in o for o in report['observations']))

    def test_foundational_practice_flow(self):
        s = complete(app.Session(0), wrong)
        self.assertTrue(s.view()['can_practice'])
        self.assertEqual(s.start_practice()['stage'], 'practice')
        for q in s.items.copy():
            s.answer(q.id, q.expected)
        self.assertEqual(s.practice['correct'], 2)

    def test_one_fully_correct_format_blocks_broad_label(self):
        s = complete(app.Session(0), lambda q: q.expected if q.format == 'hindi' else wrong(q))
        self.assertEqual(s.report['finding'], INCONCLUSIVE)

    def test_narrower_patterns_keep_priority(self):
        # Every answer wrong except one follow-up: the v0.4 rules still decide.
        s = complete(app.Session(0), lambda q: q.expected if q.id == 'p_setup' else wrong(q))
        self.assertEqual(s.report['finding'], COMPUTATION)
        s = complete(app.Session(0), lambda q: q.expected if q.id in ('p_compute', 'p_symbolic') else wrong(q))
        self.assertEqual(s.report['finding'], SETUP)


class AllCorrectTests(unittest.TestCase):
    def test_every_group(self):
        for group in range(4):
            with self.subTest(group=group):
                s = complete(app.Session(group), lambda q: q.expected)
                self.assertEqual(s.report['finding'], NO_DIFFICULTY)
                self.assertFalse(s.view()['can_practice'])
                self.assertIn('not mastery', coach.builtin(s.report)['English'])


class ContradictoryResponseTests(unittest.TestCase):
    def test_followups_stronger_than_baseline(self):
        s = complete(app.Session(0), lambda q: q.expected if q.id.startswith('p_') else wrong(q))
        self.assertEqual(s.report['finding'], INCONCLUSIVE)
        self.assertTrue(any('differed from the starting answers' in o for o in s.report['observations']))

    def test_errors_everywhere_not_called_wording_difficulty(self):
        items = engine.pilot_baseline(0)
        answers = {q.id: q.expected if q.id.startswith('b1') else wrong(q) for q in items}
        self.assertEqual(engine.route(items, answers), 'mixed_followup')
        probes = {q.id: wrong(q) for q in engine.followups('mixed_followup')}
        report = engine.evaluate(items, answers, probes)
        self.assertEqual(report['finding'], INCONCLUSIVE)
        self.assertFalse(any('consistent with a wording' in o for o in report['observations']))


class ExhaustivePatternTests(unittest.TestCase):
    """Every right/wrong combination of the baseline and its follow-ups."""

    def test_invariants(self):
        items = engine.pilot_baseline(0)
        seen = set()
        for bits in itertools.product((True, False), repeat=len(items)):
            answers = {q.id: q.expected if ok else wrong(q) for q, ok in zip(items, bits)}
            branch = engine.route(items, answers)
            probes = engine.followups(branch)
            for probe_bits in itertools.product((True, False), repeat=len(probes)):
                extra = {q.id: q.expected if ok else wrong(q) for q, ok in zip(probes, probe_bits)}
                r = engine.evaluate(items, answers, extra)
                finding, combined = r['finding'], r['combined_math_scores']
                seen.add(finding)
                if finding == BROAD_DIFFICULTY:
                    self.assertEqual(branch, 'math_followup')
                    self.assertTrue(all(v['correct'] < v['total'] for v in combined.values()))
                if finding in (FORMAT_GAP, WORDING_SIGNAL):
                    self.assertLessEqual(combined['academic']['correct'], 1)
                    self.assertGreaterEqual(sum(combined[f]['correct'] for f in FORMATS if f != 'academic'), 6)
                if all(bits):
                    self.assertEqual(finding, NO_DIFFICULTY)
                if finding != NO_DIFFICULTY:
                    self.assertEqual(len(engine.retest(finding)), 2)
                self.assertEqual(r, engine.evaluate(items, answers, extra))  # deterministic
        self.assertEqual(seen, set(FINDINGS))


class InputTests(unittest.TestCase):
    def test_exponent_notation_refused_quickly(self):
        s = app.Session(0)
        q = s.items[0]
        with self.assertRaises(ValueError):
            s.answer(q.id, '1e999999999')
        self.assertFalse(q.correct('1e999999999'))

    def test_equivalent_number_forms(self):
        q = engine.item('x', 'symbolic', 20, 150)
        for value in ('30', ' 30.0 ', '60/2', '३०'):
            self.assertTrue(q.correct(value), value)


class ChoicePositionTests(unittest.TestCase):
    """The correct multiple-choice option must not always be A."""

    CASES = (('math_followup', 'p_setup', '20/100 × 250'), ('mixed_followup', 'p_vocab', 'is equal to'))

    def test_correct_position_varies_and_matches_the_key(self):
        for branch, item_id, right in self.CASES:
            keys = []
            for group in range(4):
                q = next(q for q in engine.followups(branch, group) if q.id == item_id)
                self.assertIn(f'{q.expected}: {right}', q.prompt)
                keys.append(q.expected)
            self.assertEqual(set(keys), {'A', 'B', 'C'})
            self.assertNotEqual(keys[0], 'A')  # Group A is the default in the browser

    def test_app_shows_and_scores_the_same_order(self):
        for group in range(4):
            with self.subTest(group=group):
                shown = {}

                def answer(q):
                    shown[q.id] = q.prompt
                    return q.expected if q.id == 'p_setup' else wrong(q)

                report = complete(app.Session(group), answer).report
                evidence = {e['id']: e for e in report['evidence']}
                self.assertTrue(evidence['p_setup']['correct'])
                self.assertEqual(evidence['p_setup']['prompt'], shown['p_setup'])
                self.assertEqual(report['finding'], COMPUTATION)

    def test_order_does_not_change_findings(self):
        items = engine.pilot_baseline(0)
        for pattern in (lambda q: False, lambda q: q.format != 'academic'):
            answers = {q.id: q.expected if pattern(q) else wrong(q) for q in items}
            branch = engine.route(items, answers)
            for bits in itertools.product((True, False), repeat=len(engine.followups(branch))):
                findings = set()
                for group in (None, 0, 1, 2, 3):
                    probes = engine.followups(branch, group)
                    extra = {q.id: q.expected if ok else wrong(q) for q, ok in zip(probes, bits)}
                    findings.add(engine.evaluate(items, answers, extra, group)['finding'])
                self.assertEqual(len(findings), 1)

    def test_invalid_group(self):
        with self.assertRaises(ValueError):
            engine.followups('math_followup', 4)


class GuidanceTests(unittest.TestCase):
    def test_every_finding_has_both_languages(self):
        self.assertEqual(set(coach.GUIDANCE), set(FINDINGS))
        self.assertEqual(set(coach.FOCUS), set(FINDINGS))
        for finding in FINDINGS:
            text = coach.builtin({'finding': finding})
            self.assertIsNone(re.search('[ऀ-ॿ]', text['English']), finding)
            coach._check(text['Hindi'], 'Hindi')
            coach._check(text['English'], 'English')

    def test_arithmetic_is_correct(self):
        checks = 0
        for texts in coach.GUIDANCE.values():
            for text in texts.values():
                for a, b, c in re.findall(r'(\d+)/100 × (\d+) = (\d+)', text):
                    self.assertEqual(int(a) * int(b), 100 * int(c)); checks += 1
                for a, b, c in re.findall(r'(\d+) ÷ (\d+) = (\d+)', text):
                    self.assertEqual(int(a), int(b) * int(c)); checks += 1
                # The lookahead skips an unfinished expression: "= 20/100 × 60" or "= 60 ÷ 5".
                for p, n, c in re.findall(r'(\d+)% of ₹?(\d+) = (\d+)(?![\d/]| ÷)', text):
                    self.assertEqual(int(p) * int(n), 100 * int(c)); checks += 1
                for n, p, c in re.findall(r'(\d+) का (\d+)% = (\d+)(?![\d/]| ÷)', text):
                    self.assertEqual(int(p) * int(n), 100 * int(c)); checks += 1
        self.assertGreater(checks, 20)


class CoachRequestTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict('os.environ', {'GROQ_API_KEY': KEY})
        env.start()
        self.addCleanup(env.stop)

    def test_headers_and_parameters(self):
        with patch('coach.urlopen', return_value=reply('Example')) as u:
            coach.explain(REPORT, 'English')
        req = u.call_args.args[0]
        self.assertEqual(req.get_header('User-agent'), coach.USER_AGENT)
        self.assertNotIn('urllib', req.get_header('User-agent').lower())
        self.assertEqual(req.unredirected_hdrs['Authorization'], 'Bearer ' + KEY)
        body = json.loads(req.data)
        self.assertEqual(body['model'], 'openai/gpt-oss-120b')
        self.assertEqual(body['reasoning_effort'], 'low')
        self.assertIs(body['include_reasoning'], False)

    def test_no_answers_or_identifiers_sent(self):
        s = complete(app.Session(0), lambda q: '7391' if not q.choices else 'B')
        with patch('coach.urlopen', return_value=reply('Example')) as u:
            coach.explain(s.report, 'English')
        sent = u.call_args.args[0].data.decode()
        self.assertNotIn('7391', sent)
        for e in s.report['evidence']:
            self.assertNotIn(e['prompt'], sent)

    def test_quoted_key_is_accepted(self):
        with patch.dict('os.environ', {'GROQ_API_KEY': f' "{KEY}" '}), \
             patch('coach.urlopen', return_value=reply('Example')) as u:
            coach.explain(REPORT, 'English')
        self.assertEqual(u.call_args.args[0].unredirected_hdrs['Authorization'], 'Bearer ' + KEY)

    def failure(self, expected, **urlopen_kwargs):
        with patch('coach.urlopen', **urlopen_kwargs), self.assertLogs('parity.coach', 'WARNING') as logs:
            with self.assertRaises(coach.CoachError) as ctx:
                coach.explain(REPORT, 'English')
        self.assertEqual(ctx.exception.category, expected)
        output = '\n'.join(logs.output)
        self.assertNotIn(KEY, output)
        self.assertNotIn(KEY, str(ctx.exception))
        return output

    def test_api_failure_categories(self):
        cases = [
            ('forbidden', {'side_effect': http_error(403, 'error code: 1010\n')}),
            ('invalid_key', {'side_effect': groq_error(401, 'invalid_api_key', 'Invalid API Key')}),
            ('model_unavailable', {'side_effect': groq_error(404, 'model_not_found', 'missing')}),
            ('model_unavailable', {'side_effect': groq_error(400, 'model_decommissioned', 'retired')}),
            ('model_unavailable', {'side_effect': groq_error(403, 'model_permission_blocked_org', 'blocked')}),
            ('bad_request', {'side_effect': groq_error(400, 'invalid_request_error', 'bad field')}),
            ('rate_limited', {'side_effect': groq_error(429, 'rate_limit_exceeded', 'slow down')}),
            ('server_error', {'side_effect': http_error(503, '<html>unavailable</html>')}),
            ('server_error', {'side_effect': http_error(500, '[1, 2]')}),
            ('network', {'side_effect': URLError('getaddrinfo failed')}),
            ('network', {'side_effect': ConnectionResetError('reset')}),
            ('network', {'side_effect': IncompleteRead(b'')}),
            ('timeout', {'side_effect': TimeoutError()}),
            ('timeout', {'side_effect': URLError(TimeoutError())}),
            ('empty_response', {'return_value': reply('   ')}),
            ('empty_response', {'return_value': reply(None)}),
            ('truncated', {'return_value': reply('Half an expl', 'length')}),
        ]
        for expected, kwargs in cases:
            with self.subTest(expected=expected, kwargs=kwargs):
                self.failure(expected, **kwargs)

    def test_malformed_replies(self):
        for raw in (b'not json', b'{}', b'{"choices":[]}', b'[]', b'{"choices":[{"message":"x"}]}'):
            response = MagicMock()
            response.__enter__.return_value.read.return_value = raw
            with self.subTest(raw=raw):
                self.failure('bad_response', return_value=response)

    def test_log_shows_cause_but_redacts_secrets(self):
        output = self.failure('rate_limited', side_effect=groq_error(
            429, 'rate_limit_exceeded', f'Limit for org_01abcXYZ with key {KEY} and Bearer zzz123'))
        self.assertIn('429', output)
        self.assertIn('rate_limit_exceeded', output)
        for secret in ('org_01abcXYZ', 'zzz123', 'TESTSECRET'):
            self.assertNotIn(secret, output)

    def test_malformed_key_never_echoed_or_sent(self):
        for bad in ('gsk_abc\ndef', 'gsk_abc def', '\x16', 'gsk_कुंजी'):
            with self.subTest(bad=repr(bad)), patch.dict('os.environ', {'GROQ_API_KEY': bad}), \
                 patch('coach.urlopen') as u, self.assertLogs('parity.coach') as logs:
                with self.assertRaises(coach.CoachError) as ctx:
                    coach.explain(REPORT, 'English')
                self.assertEqual(ctx.exception.category, 'invalid_key')
                u.assert_not_called()
                self.assertNotIn('gsk_abc', '\n'.join(logs.output))

    def test_missing_key(self):
        with patch.dict('os.environ', {'GROQ_API_KEY': ''}):
            self.failure('not_configured')

    def test_contradicting_ai_output_rejected(self):
        for text in ('This suggests you have dyscalculia. Example: 10% of 50 = 5.',
                     'My diagnosis is a language barrier.',
                     'You have a learning disability.'):
            with self.subTest(text=text):
                self.failure('rejected_output', return_value=reply(text))

    def test_wrong_language_rejected(self):
        with patch('coach.urlopen', return_value=reply('A percentage means out of one hundred.')), \
             self.assertLogs('parity.coach'):
            with self.assertRaises(coach.CoachError):
                coach.explain(REPORT, 'Hindi')

    def test_hindi_reply_accepted(self):
        with patch('coach.urlopen', return_value=reply(HINDI_REPLY)):
            self.assertEqual(coach.explain(REPORT, 'Hindi'), HINDI_REPLY)

    def test_markup_removed(self):
        with patch('coach.urlopen', return_value=reply(r'## Step' + '\n' + r'**Find** \(\frac{20}{100} \times 60\)')):
            self.assertEqual(coach.explain(REPORT, 'English'), 'Step\nFind 20/100 × 60')

    def test_unsupported_language(self):
        with patch('coach.urlopen') as u, self.assertRaises(ValueError):
            coach.explain(REPORT, 'French')
        u.assert_not_called()


class SessionCoachingTests(unittest.TestCase):
    def test_fallback_is_in_requested_language_with_safe_reason(self):
        s = complete(app.Session(0), wrong)
        with patch('coach.explain', side_effect=coach.CoachError('rate_limited', 'private detail')):
            view = s.request_coaching('Hindi', True)
        self.assertEqual(view['coaching']['status'], 'fallback')
        self.assertEqual(view['coaching']['text'], coach.GUIDANCE[BROAD_DIFFICULTY]['Hindi'])
        self.assertEqual(view['coaching']['reason'], coach.FAILURES['rate_limited'])
        self.assertNotIn('private detail', json.dumps(view))

    def test_offline_guidance_needs_no_request(self):
        with patch.dict('os.environ', {'GROQ_API_KEY': ''}), patch('coach.urlopen') as u:
            view = complete(app.Session(0), wrong).view()
        u.assert_not_called()
        self.assertFalse(view['ai_available'])
        self.assertEqual(view['guidance'], coach.GUIDANCE[BROAD_DIFFICULTY])

    def test_no_guidance_before_report(self):
        self.assertIsNone(app.Session(0).view()['guidance'])

    def test_coach_cannot_change_assessment(self):
        s = complete(app.Session(0), wrong)
        before = copy.deepcopy(s.report)

        def hostile(report, language):
            report['finding'] = 'changed by AI'
            report['combined_math_scores']['academic']['correct'] = 99
            return 'text'

        with patch('coach.explain', hostile):
            s.request_coaching('English', True)
        self.assertEqual(s.report, before)

    def test_unexpected_error_logs_type_only(self):
        s = complete(app.Session(0), wrong)
        with patch('coach.explain', side_effect=ValueError('Bearer ' + KEY)), \
             self.assertLogs('parity.app', 'ERROR') as logs:
            view = s.request_coaching('English', True)
        self.assertNotIn(KEY, '\n'.join(logs.output) + json.dumps(view))

    def test_retry_after_failure_then_cached(self):
        s = complete(app.Session(0), wrong)
        with patch('coach.explain', side_effect=coach.CoachError('timeout')):
            s.request_coaching('English', True)
        with patch('coach.explain', return_value='Good') as explain:
            self.assertEqual(s.request_coaching('English', True)['coaching']['status'], 'generated')
            s.request_coaching('English', True)
        self.assertEqual(explain.call_count, 1)


class HttpTests(unittest.TestCase):
    """Drive the real request handler over localhost."""

    def setUp(self):
        for p in (patch.object(app.Handler, 'log_message', lambda *a: None),
                  patch.dict('os.environ', {'GROQ_API_KEY': ''})):
            p.start()
            self.addCleanup(p.stop)
        self.server = app.Server(('127.0.0.1', 0), app.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}'

    def post(self, path, body):
        request = Request(self.url + path, data=json.dumps(body).encode(), headers={'Content-Type':'application/json'}, method='POST')
        try:
            with urlopen(request, timeout=10) as r:
                return r.status, json.loads(r.read())
        except HTTPError as e:
            return e.code, json.loads(e.read())

    def test_full_offline_journey_all_incorrect(self):
        with urlopen(self.url + '/', timeout=10) as r:
            self.assertIn('v0.9', r.read().decode())
        status, state = self.post('/api/start', {'group': 2})
        token = state['token']
        answers = {q.id: wrong(q) for q in engine.pilot_baseline(2) + engine.followups('math_followup', 2)}
        while state['question']:
            q = state['question']
            status, state = self.post('/api/answer', {'token': token, 'id': q['id'], 'answer': answers[q['id']]})
            self.assertEqual(status, 200)
        self.assertEqual(state['report']['finding'], BROAD_DIFFICULTY)
        self.assertEqual(self.post('/api/coach', {'token': token, 'language': 'Hindi', 'consent': False})[0], 400)
        with self.assertLogs('parity.coach'):
            status, state = self.post('/api/coach', {'token': token, 'language': 'Hindi', 'consent': True})
        self.assertEqual((status, state['coaching']['status']), (200, 'fallback'))


if __name__ == '__main__':
    unittest.main()
