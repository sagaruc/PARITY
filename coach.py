"""Optional teaching support. Never used for scoring or classification.

Two layers:
  1. builtin() - fixed English/Hindi explanations matched to the finding (works offline).
  2. explain() - optional Groq rewrite of the same fixed guidance, after consent.

Run `python coach.py` to test a Groq key and see why a request fails.
"""
import json
import logging
import os
import re
import socket
import sys
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from engine import (BROAD_DIFFICULTY, COMPUTATION, FORMAT_GAP, INCONCLUSIVE,
                    NO_DIFFICULTY, SETUP, WORDING_SIGNAL)

MODEL = 'openai/gpt-oss-120b'
URL = 'https://api.groq.com/openai/v1/chat/completions'
# Required: Groq's Cloudflare layer rejects the default "Python-urllib/x.y" agent
# with HTTP 403 "error code: 1010" before the API key is even checked.
USER_AGENT = 'PARITY/0.5'
TIMEOUT_SECONDS = 20
# Reasoning tokens share this budget with the visible answer, and Hindi needs more
# tokens per word than English.
MAX_TOKENS = 1600

log = logging.getLogger('parity.coach')

# Safe, fixed text per failure category. These may be shown in the browser.
FAILURES = {
    'not_configured': 'No Groq API key is set.',
    'invalid_key': 'Groq did not accept the API key.',
    'forbidden': 'Groq or its network filter refused this request.',
    'model_unavailable': 'The configured AI model is not available to this key.',
    'bad_request': 'Groq rejected the request settings.',
    'rate_limited': 'Groq rate limit reached. Wait a minute and try again.',
    'server_error': 'Groq had a temporary server problem. Try again.',
    'network': 'Could not reach Groq. Check the internet connection.',
    'timeout': 'Groq took too long to reply. Try again.',
    'bad_response': 'Groq sent a reply that could not be read.',
    'empty_response': 'The AI returned no explanation.',
    'truncated': 'The AI explanation was cut off.',
    'rejected_output': 'The AI reply did not pass PARITY safety checks.',
    'internal': 'The explanation could not be generated.',
}


class CoachError(RuntimeError):
    def __init__(self, category, detail=''):
        self.category = category
        self.message = FAILURES[category]
        self.detail = detail
        super().__init__(f'{category}: {detail}' if detail else category)


FOCUS = {
    NO_DIFFICULTY: 'Give one slightly harder percentage challenge. Do not claim general mastery.',
    FORMAT_GAP: 'Practise reading a word problem in parts: the percentage, the base amount, what is asked. The English phrase "amounts to" means "is equal to". The cause of the difference between wordings is uncertain.',
    WORDING_SIGNAL: 'Explain the English phrase "amounts to" (it means "is equal to") with a short example. Say this is only a possibility.',
    SETUP: 'Show how to turn a sentence into percentage/100 x quantity, naming which number goes where.',
    COMPUTATION: 'Show how to turn a percentage into a fraction and multiply in small steps.',
    BROAD_DIFFICULTY: 'Start from the foundation: percent means "out of 100". Use 10% and 50% of small numbers. Be encouraging. The underlying cause is uncertain.',
    INCONCLUSIVE: 'Give general percentage practice. Say that no clear pattern was found.',
}

GUIDANCE = {
    NO_DIFFICULTY: {
        'English': ('All starting questions were answered correctly. This shows success on this small sample only, not mastery of all maths.\n'
                    'Try a harder step: 15% is 10% plus 5%.\n'
                    'Example: 10% of 80 = 8 and 5% of 80 = 4, so 15% of 80 = 12.\n'
                    'Try it: what is 15% of 60?'),
        'Hindi': ('शुरू के सभी सवालों के जवाब सही थे। यह सिर्फ़ इन थोड़े-से सवालों का नतीजा है, पूरे गणित पर पकड़ का सबूत नहीं।\n'
                  'अब थोड़ा कठिन कदम: 15% का मतलब है 10% और 5% को जोड़ना।\n'
                  'उदाहरण: 80 का 10% = 8 और 80 का 5% = 4, इसलिए 80 का 15% = 12।\n'
                  'खुद करें: 60 का 15% कितना है?'),
    },
    FORMAT_GAP: {
        'English': ('There were more errors with the formal English wording than with the other formats. The reason is not certain.\n'
                    'Read a question in three parts: (1) the percentage, (2) the total amount, (3) what is asked.\n'
                    '"Amounts to" means "is equal to".\n'
                    'Example: "A fee amounts to 20% of ₹60" means fee = 20/100 × 60 = 12 rupees.\n'
                    'Try it: a charge amounts to 10% of ₹70. How much is the charge?'),
        'Hindi': ('औपचारिक अंग्रेज़ी वाले सवालों में बाकी तरीकों से ज़्यादा गलतियाँ हुईं। इसका कारण पक्का नहीं है।\n'
                  'सवाल को तीन हिस्सों में पढ़ें: (1) प्रतिशत, (2) कुल रकम, (3) क्या पूछा गया है।\n'
                  'अंग्रेज़ी में "amounts to" का मतलब है "के बराबर है"।\n'
                  'उदाहरण: "A fee amounts to 20% of ₹60" का मतलब है: फ़ीस = 20/100 × 60 = 12 रुपये।\n'
                  'खुद करें: A charge amounts to 10% of ₹70. कितने रुपये?'),
    },
    WORDING_SIGNAL: {
        'English': ('The phrase "amounts to" may have made some questions harder. This is a possibility, not a conclusion.\n'
                    '"Amounts to" means "is equal to".\n'
                    'Example: "A fee amounts to 20% of ₹60" means fee = 20/100 × 60 = 12 rupees.\n'
                    'Try it: a charge amounts to 10% of ₹70. How much is the charge?'),
        'Hindi': ('हो सकता है कि "amounts to" वाक्यांश से कुछ सवाल कठिन लगे हों। यह सिर्फ़ एक संभावना है, पक्का निष्कर्ष नहीं।\n'
                  'अंग्रेज़ी में "amounts to" का मतलब है "के बराबर है"।\n'
                  'उदाहरण: "A fee amounts to 20% of ₹60" का मतलब है: फ़ीस = 20/100 × 60 = 12 रुपये।\n'
                  'खुद करें: A charge amounts to 10% of ₹70. कितने रुपये?'),
    },
    SETUP: {
        'English': ('Practise setting up the calculation before solving it.\n'
                    'Rule: percentage ÷ 100 × quantity. The quantity is the number that comes after "of".\n'
                    'Example: 20% of 60 = 20/100 × 60 = 12.\n'
                    'Try it: write the expression for 10% of 70, then solve it.'),
        'Hindi': ('हल करने से पहले गणना को सही तरह लिखने का अभ्यास करें।\n'
                  'नियम: प्रतिशत ÷ 100 × संख्या। "60 का 20%" में संख्या 60 है और प्रतिशत 20 है।\n'
                  'उदाहरण: 60 का 20% = 20/100 × 60 = 12।\n'
                  'खुद करें: 70 का 10% निकालने का तरीका लिखें, फिर हल करें।'),
    },
    COMPUTATION: {
        'English': ('Practise the calculation in small steps.\n'
                    'Step 1: turn the percentage into a fraction (20% = 1/5).\n'
                    'Step 2: multiply the quantity by the numerator, then divide by the denominator.\n'
                    'Example: 20% of 60 = 60 ÷ 5 = 12.\n'
                    'Try it: what is 25% of 40?'),
        'Hindi': ('गणना को छोटे-छोटे कदमों में करने का अभ्यास करें।\n'
                  'कदम 1: प्रतिशत को भिन्न में बदलें (20% = 1/5)।\n'
                  'कदम 2: संख्या को अंश से गुणा करें, फिर हर से भाग दें।\n'
                  'उदाहरण: 60 का 20% = 60 ÷ 5 = 12।\n'
                  'खुद करें: 40 का 25% कितना है?'),
    },
    BROAD_DIFFICULTY: {
        'English': ('There were errors in every question format. The reason is not certain, and it is fine to start from the basics.\n'
                    '"Percent" means "out of 100".\n'
                    'Half: 50% of 60 = 60 ÷ 2 = 30.\n'
                    'One tenth: 10% of 60 = 60 ÷ 10 = 6.\n'
                    'Try it: what is 50% of 40? What is 10% of 40?'),
        'Hindi': ('हर तरह के सवालों में कुछ जवाब सही नहीं थे। इसका कारण पक्का नहीं है, और बुनियाद से शुरू करना बिल्कुल ठीक है।\n'
                  '"प्रतिशत" का मतलब है "100 में से"।\n'
                  'आधा: 60 का 50% = 60 ÷ 2 = 30।\n'
                  'दसवाँ हिस्सा: 60 का 10% = 60 ÷ 10 = 6।\n'
                  'खुद करें: 40 का 50% कितना है? 40 का 10% कितना है?'),
    },
    INCONCLUSIVE: {
        'English': ('There is no clear pattern yet, so here is general practice.\n'
                    'Rule: percentage ÷ 100 × quantity.\n'
                    'Example: 20% of 60 = 20/100 × 60 = 12.\n'
                    'Check your answer: 10% of 60 is 6, so 20% should be twice that.\n'
                    'Try it: what is 25% of 40?'),
        'Hindi': ('अभी कोई साफ़ पैटर्न नहीं दिखा है, इसलिए यह सामान्य अभ्यास है।\n'
                  'नियम: प्रतिशत ÷ 100 × संख्या।\n'
                  'उदाहरण: 60 का 20% = 20/100 × 60 = 12।\n'
                  'जाँचें: 60 का 10% = 6, तो 20% इसका दोगुना होना चाहिए।\n'
                  'खुद करें: 40 का 25% कितना है?'),
    },
}

SYSTEM_PROMPT = (
    'You are a careful, encouraging maths teacher for a school student. Explain the supplied practice guidance '
    'in the requested language in 80-130 words. Use short sentences and everyday words. Use one new worked '
    'percentage example with easy numbers, shown in numbered steps, and end with one self-check question. '
    'For Hindi, write simple spoken Hindi in Devanagari script with digits 0-9; keep quoted English phrases in English. '
    'Do not diagnose, mention disorders or disabilities, judge ability or intelligence, change or add assessment '
    'findings, state a cause as certain, claim improvement, or refer to personal data. '
    'Use plain text only: no markdown, no tables, no LaTeX. Write multiplication as × and fractions as 1/5.'
)

# Fail-closed check: a matching reply is discarded and the fixed guidance is shown.
# This is a keyword heuristic, not a guarantee that AI text is correct or safe.
BLOCKED = re.compile(r'diagnos|dyscalculi|dyslexi|disabilit|disorder|learning difficulty|intelligence|'
                     r'निदान|डिस्कैलकुलिया|डिस्लेक्सिया|विकलांग', re.IGNORECASE)


def builtin(report):
    """Fixed English and Hindi guidance matched to the deterministic finding."""
    return dict(GUIDANCE.get(report['finding'], GUIDANCE[INCONCLUSIVE]))


def _key():
    # Tolerate quotes copied from shell commands such as: set KEY="gsk_..."
    return os.environ.get('GROQ_API_KEY', '').strip().strip('"\'').strip()


def available():
    return bool(_key())


def key_problem(key):
    """Describe an obviously malformed key without ever echoing it."""
    if not key.isascii() or not key.isprintable() or ' ' in key:
        return 'key contains spaces, control characters or non-English characters (try pasting it again)'
    return None


def _redact(text, key=''):
    text = str(text)
    if key:
        text = text.replace(key, '[REDACTED]')
    text = re.sub(r'gsk_[A-Za-z0-9_\-]+|Bearer\s+\S+', '[REDACTED]', text)
    text = re.sub(r'org_[A-Za-z0-9]+', 'org_[REDACTED]', text)
    return ' '.join(text.split())[:300]


def _http_failure(error, key):
    """Map an HTTP error to a category plus a redacted diagnostic string."""
    try:
        body = error.read(4000).decode('utf-8', 'replace')
    except (OSError, HTTPException, AttributeError):
        body = ''
    code, message = '', body
    try:
        info = json.loads(body)['error']
        code, message = str(info.get('code') or info.get('type') or ''), info.get('message', '')
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    status = error.code
    if status == 401:
        category = 'invalid_key'
    elif status == 404 or code in ('model_not_found', 'model_decommissioned'):
        category = 'model_unavailable'
    elif status == 403:
        category = 'model_unavailable' if code.startswith('model_') else 'forbidden'
    elif status == 429:
        category = 'rate_limited'
    elif status >= 500:
        category = 'server_error'
    else:
        category = 'bad_request'
    return CoachError(category, _redact(f'HTTP {status} {code} {message}', key))


def _clean(text):
    """The page shows plain text, so remove common markdown and LaTeX leftovers."""
    text = re.sub(r'\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}', r'\1/\2', text)
    for old, new in (('\\times', '×'), ('\\div', '÷'), ('\\%', '%'), ('\\(', ''), ('\\)', ''),
                     ('\\[', ''), ('\\]', ''), ('**', ''), ('__', ''), ('`', ''), ('$$', '')):
        text = text.replace(old, new)
    return re.sub(r'(?m)^\s*#{1,6}\s*', '', text).strip()


def _check(text, language):
    if BLOCKED.search(text):
        raise CoachError('rejected_output', 'reply used diagnostic or ability-judging wording')
    if language == 'Hindi':
        devanagari = sum('\u0900' <= c <= '\u097f' for c in text)
        latin = sum(c.isascii() and c.isalpha() for c in text)
        if devanagari < 20 or devanagari < latin:
            raise CoachError('rejected_output', 'Hindi was requested but the reply was not mainly Hindi')


def _request(report, language, key):
    guidance = report['support']
    if report.get('finding') in FOCUS:
        guidance += ' Teaching focus: ' + FOCUS[report['finding']]
    # Only fixed engine-selected text is sent. No raw answers, scores, tokens, or identities.
    payload = {'model': MODEL, 'reasoning_effort': 'low', 'include_reasoning': False,
               'temperature': 0.3, 'max_completion_tokens': MAX_TOKENS,
               'messages': [{'role': 'system', 'content': SYSTEM_PROMPT},
                            {'role': 'user', 'content': json.dumps(
                                {'language': language, 'practice_guidance': guidance}, ensure_ascii=False)}]}
    req = Request(URL, data=json.dumps(payload).encode('utf-8'), method='POST',
                  headers={'Content-Type': 'application/json', 'Accept': 'application/json',
                           'User-Agent': USER_AGENT})
    # Unredirected: the key is never forwarded if the server answers with a redirect.
    req.add_unredirected_header('Authorization', 'Bearer ' + key)
    return req


def _call(report, language, key):
    if not key:
        raise CoachError('not_configured')
    problem = key_problem(key)
    if problem:
        # Checked here because urllib's own "invalid header" error would include the key.
        raise CoachError('invalid_key', problem)
    try:
        with urlopen(_request(report, language, key), timeout=TIMEOUT_SECONDS) as resp:
            raw = resp.read(200000)
    except HTTPError as e:
        raise _http_failure(e, key) from None
    except (TimeoutError, socket.timeout):  # distinct classes before Python 3.10
        raise CoachError('timeout', f'no reply within {TIMEOUT_SECONDS}s') from None
    except URLError as e:
        category = 'timeout' if isinstance(e.reason, (TimeoutError, socket.timeout)) else 'network'
        raise CoachError(category, _redact(e.reason, key)) from None
    except (OSError, HTTPException) as e:
        raise CoachError('network', _redact(f'{type(e).__name__}: {e}', key)) from None
    try:
        choice = json.loads(raw)['choices'][0]
        content = choice['message'].get('content')
        finish = choice.get('finish_reason')
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise CoachError('bad_response', f'unexpected reply shape ({len(raw)} bytes)') from None
    if finish == 'length':
        raise CoachError('truncated', f'finish_reason=length at {MAX_TOKENS} tokens')
    text = _clean(content) if isinstance(content, str) else ''
    if not text:
        raise CoachError('empty_response', f'finish_reason={_redact(finish)}')
    _check(text, language)
    return text[:3000]


def explain(report, language):
    if language not in ('English', 'Hindi'):
        raise ValueError('Choose English or Hindi')
    try:
        return _call(report, language, _key())
    except CoachError as e:
        # Never log headers, the payload, the key or the model's reply.
        log.warning('AI request failed [%s] model=%s: %s', e.category, MODEL, e.detail or e.message)
        raise


def main():
    import getpass
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')
    if not available():
        os.environ['GROQ_API_KEY'] = getpass.getpass('Groq API key (hidden; not saved): ').strip()
    sample = {'finding': INCONCLUSIVE, 'support': 'Practise finding a percentage of a quantity.'}
    ok = True
    for language in ('English', 'Hindi'):
        try:
            text = explain(sample, language)
            print(f'\n[{language}] OK\n{text}')
        except CoachError as e:
            ok = False
            print(f'\n[{language}] FAILED ({e.category}): {e.message}')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
