"""The only benchmark module that touches production code (read-only use of engine.py).

Answer keys are worked out here from the question text, not copied from the
engine's `expected` field, so a wrong engine key shows up as a defect.
"""
import hashlib
import importlib.util
import re
import sys
from fractions import Fraction
from pathlib import Path

from spec import FINDINGS

BASELINE_ID = re.compile(r'b([12])_(academic|simple|hindi|symbolic)$')
FOLLOWUP_ID = {'p_academic': 'academic_followup', 'p_simple': 'simple_followup', 'p_vocab': 'vocab',
               'p_setup': 'setup', 'p_compute': 'compute', 'p_symbolic': 'symbolic_followup'}
CHOICE_TRUTH = {'p_vocab': 'is equal to', 'p_setup': '20/100 × 250'}
NUMERIC_PATTERNS = (  # (regex, function of the two captured integers)
    (r'amounts to (\d+)% of a base amount of ₹(\d+)', lambda r, b: Fraction(r * b, 100)),
    (r'is (\d+)% of ₹(\d+)\.', lambda r, b: Fraction(r * b, 100)),
    (r'₹(\d+) का (\d+)%', lambda b, r: Fraction(r * b, 100)),
    (r'\((\d+)/100\) × (\d+)', lambda r, b: Fraction(r * b, 100)),
    (r'Calculate 1/(\d+) × (\d+)', lambda d, n: Fraction(n, d)),
)


class BenchmarkError(Exception):
    """The benchmark cannot interpret a scenario or a production item."""


def independent_key(item):
    if item.choices:
        options = dict((text, letter) for letter, text in
                       re.findall(r'([ABC]): (.*?)(?=; [ABC]: |\.$)', item.prompt))
        try:
            return options[CHOICE_TRUTH[item.id]]
        except KeyError:
            raise BenchmarkError(f'unrecognised choice item {item.id}') from None
    for pattern, solve in NUMERIC_PATTERNS:
        found = re.search(pattern, item.prompt)
        if found:
            return str(solve(*map(int, found.groups())))
    raise BenchmarkError(f'unrecognised question wording for {item.id}')


def answer_for(item, right):
    key = independent_key(item)
    if right:
        return key
    if item.choices:
        return next(c for c in item.choices if c != key)
    return str(Fraction(key) + 1)


class Engine:
    def __init__(self, directory):
        self.path = Path(directory).resolve() / 'engine.py'
        spec = importlib.util.spec_from_file_location('benchmarked_engine', self.path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = previous
        self.module = module
        self.sha256 = hashlib.sha256(self.path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        self.codes = {text: code for code, text in FINDINGS.items()}

    def presented_roles(self, group):
        """Baseline roles such as ('hindi', 0), in the order this group sees them."""
        roles = []
        for item in self.module.pilot_baseline(group):
            block, fmt = BASELINE_ID.match(item.id).groups()
            roles.append((fmt, int(block) - 1))
        return roles

    def run(self, group, baseline, followups):
        """Return (finding code, defects) for one right/wrong pattern."""
        engine = self.module
        items = engine.pilot_baseline(group)
        intended, answers = {}, {}
        for item in items:
            block, fmt = BASELINE_ID.match(item.id).groups()
            intended[item.id] = baseline[fmt][int(block) - 1]
            answers[item.id] = answer_for(item, intended[item.id])
        probes = engine.followups(engine.route(items, answers), group)
        extra = {}
        for item in probes:
            role = FOLLOWUP_ID.get(item.id)
            if role not in followups:
                raise BenchmarkError(f'no response supplied for follow-up "{role or item.id}"')
            intended[item.id] = followups[role]
            extra[item.id] = answer_for(item, followups[role])
        report = engine.evaluate(items, answers, extra, group)
        defects = [f'answer key or scoring mismatch on {e["id"]}' for e in report['evidence']
                   if e['correct'] != bool(intended[e['id']])]
        code = self.codes.get(report['finding'], 'UNKNOWN')
        if code == 'UNKNOWN':
            defects.append(f'undocumented finding text: {report["finding"]!r}')
        return code, defects
