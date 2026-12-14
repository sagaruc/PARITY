"""PARITY v0.9: deterministic, exploratory percentage assessment (not a validated diagnostic)."""
from dataclasses import dataclass
from fractions import Fraction
from random import Random

FORMATS = ('academic', 'simple', 'hindi', 'symbolic')
FORMAT_NAMES = {'academic': 'academic English', 'simple': 'plain English', 'hindi': 'Hindi', 'symbolic': 'symbolic maths'}
WORDING_SIGNAL = 'possible academic-English wording barrier'
FORMAT_GAP = 'academic-English performance gap; cause uncertain'
SETUP = 'possible percentage-setup difficulty'
COMPUTATION = 'possible computation difficulty'
BROAD_DIFFICULTY = 'difficulty observed across all tested formats; cause uncertain'
NO_DIFFICULTY = 'no difficulty observed on this sample'
INCONCLUSIVE = 'inconclusive'


def parse_number(text):
    """Exact rational value of a typed answer.

    Exponent notation is refused: Fraction('1e999999999') would freeze the server.
    """
    text = str(text).strip()
    if 'e' in text.lower():
        raise ValueError('Exponent notation is not accepted')
    return Fraction(text)

@dataclass(frozen=True)
class Item:
    id: str
    format: str
    prompt: str
    expected: str
    choices: tuple = ()
    family: str = ""
    rate: int = 0
    base: int = 0

    def public(self):
        return {'id': self.id, 'format': self.format, 'prompt': self.prompt,
                'choices': list(self.choices)}

    def correct(self, answer):
        try:
            if self.choices:
                return str(answer).strip().upper() == self.expected
            return parse_number(answer) == Fraction(self.expected)
        except (ValueError, ZeroDivisionError, TypeError):
            return False


def item(id, fmt, rate, base):
    prompts = {
        'academic': f'A contribution amounts to {rate}% of a base amount of ₹{base}. Determine the amount of the contribution (in rupees).',
        'simple': f'A contribution is {rate}% of ₹{base}. How many rupees is the contribution?',
        'hindi': f'एक योगदान ₹{base} का {rate}% है। योगदान कितने रुपये है?',
        'symbolic': f'Calculate ({rate}/100) × {base}.',
    }
    return Item(id, fmt, prompts[fmt], str(Fraction(rate * base, 100)), family=f"percentage-of-{rate}", rate=rate, base=base)


def baseline(seed=42):
    """Counterbalance base numbers across formats and shuffle presentation order."""
    rng = Random(seed)
    result = []
    for block, (rate, numbers) in enumerate(((20, [150, 250, 350, 450]), (25, [120, 160, 200, 240])), 1):
        rng.shuffle(numbers)
        result.extend(item(f'b{block}_{fmt}', fmt, rate, base) for fmt, base in zip(FORMATS, numbers))
    rng.shuffle(result)
    return result


def _require(items, answers):
    missing = [q.id for q in items if q.id not in answers or not str(answers[q.id]).strip() or answers[q.id] is None]
    if missing:
        raise ValueError('Missing responses: ' + ', '.join(missing))


def scores(items, answers):
    _require(items, answers)
    return {fmt: {'correct': sum(q.correct(answers[q.id]) for q in items if q.format == fmt),
                  'total': sum(q.format == fmt for q in items)} for fmt in FORMATS}


def route(items, answers):
    s = scores(items, answers)
    other = sum(s[f]['correct'] for f in FORMATS if f != 'academic')
    total = sum(s[f]['correct'] for f in FORMATS)
    if s['academic']['correct'] <= 1 and other >= 5:
        return 'format_followup'
    if total <= 3:
        return 'math_followup'
    if total == 8:
        return 'no_observed_difficulty'
    return 'mixed_followup'


def choice_item(id, fmt, stem, answer, distractors, position):
    """Three-option item with the correct option at `position` (0 = A)."""
    options = list(distractors)
    options.insert(position, answer)
    listed = '; '.join(f'{letter}: {option}' for letter, option in zip('ABC', options))
    return Item(id, fmt, f'{stem} {listed}.', 'ABC'[position], ('A', 'B', 'C'))


def followups(branch, group=None):
    """Follow-up items. A pilot group (0-3) moves the correct choice between A, B and C.

    group=None keeps the original order (correct answer A) for the command-line demo.
    Pass the same group to evaluate(), or the choices will be scored against the wrong key.
    """
    if group is None:
        setup_at = vocab_at = 0
    elif type(group) is int and group in range(4):
        setup_at, vocab_at = (group + 1) % 3, (group + 2) % 3
    else:
        raise ValueError('Group must be 0–3')
    if branch in ('format_followup', 'mixed_followup'):
        return [item('p_academic', 'academic', 20, 550), item('p_simple', 'simple', 20, 650),
                choice_item('p_vocab', 'vocabulary', 'In this context, what does “amounts to” mean?',
                            'is equal to', ('is subtracted from', 'is added to'), vocab_at)]
    if branch == 'math_followup':
        return [choice_item('p_setup', 'setup', 'Which expression calculates 20% of 250?',
                            '20/100 × 250', ('250 − 20', '250/20'), setup_at),
                Item('p_compute', 'computation', 'Calculate 1/5 × 350.', '70'),
                item('p_symbolic', 'symbolic', 25, 280)]
    return []


def evaluate(items, answers, probe_answers=None, group=None):
    branch = route(items, answers)
    probes = followups(branch, group)
    probe_answers = {} if probe_answers is None else probe_answers
    _require(probes, probe_answers)
    p = {q.id: q.correct(probe_answers[q.id]) for q in probes}
    label = INCONCLUSIVE
    support = 'Try more matched examples and review reasoning with a teacher.'
    combined = scores(list(items) + probes, {**answers, **probe_answers})
    observations = []
    if branch == 'no_observed_difficulty':
        label = NO_DIFFICULTY
        support = 'Try another mathematical skill; this is not evidence of general mastery.'
    elif branch in ('format_followup', 'mixed_followup'):
        ac = combined['academic']
        other = sum(combined[f]['correct'] for f in FORMATS if f != 'academic')
        other_n = sum(combined[f]['total'] for f in FORMATS if f != 'academic')
        if p['p_academic']:
            followup_note = 'correct; counterevidence to a consistent wording difficulty.'
        elif other >= 6:
            followup_note = 'incorrect; consistent with a wording difficulty, but does not confirm it.'
        else:
            # Errors elsewhere too, so an academic error says nothing specific about wording.
            followup_note = 'incorrect; other formats also had errors, so this does not point to wording specifically.'
        observations = [f"Academic English: {ac['correct']}/{ac['total']}; other maths formats: {other}/{other_n}.",
                        'Vocabulary probe: ' + ('correct' if p['p_vocab'] else 'incorrect') + ' (one item only).',
                        'Academic follow-up: ' + followup_note]
        # Transparent pilot rules, not calibrated probabilities or a diagnosis.
        # Use repeated observations; vocabulary is supporting evidence, not a math score.
        if ac['total'] == 3 and other_n == 7 and ac['correct'] <= 1 and other >= 6:
            label = FORMAT_GAP
            support = 'Review the wording of matched examples, then practise with fresh questions. The cause of this gap is uncertain.'
            if ac['correct'] == 0 and not p['p_vocab']:
                label = WORDING_SIGNAL
                support = 'In this context, “amounts to” means “is equal to”. The contribution is the stated percentage of the base amount.'
            elif not p['p_vocab']:
                support = 'Review the phrase “amounts to” (meaning “is equal to”) and try fresh examples. The wording may contribute to the gap, but the cause is uncertain.'
        else:
            observations.append('The sample does not meet the provisional format-gap rule (at least two academic errors and six correct answers in seven other maths items).')
    elif branch == 'math_followup':
        base = scores(items, answers)
        total = sum(base[f]['correct'] for f in FORMATS)
        observations = [f"Starting questions: {total}/{len(items)} correct.",
                        'Equation-setup follow-up: ' + ('correct' if p['p_setup'] else 'incorrect') + ' (one three-choice item; a guess can be right).',
                        'Computation follow-up: ' + ('correct' if p['p_compute'] else 'incorrect') + ' (one item only).',
                        'Symbolic follow-up: ' + ('correct' if p['p_symbolic'] else 'incorrect') + ' (one item only).']
        # Narrower patterns are checked first. A specific finding must not rest on one item alone,
        # so each also needs the starting calculations to agree (evidence rule A).
        symbolic_start = base['symbolic']
        setup_pattern = not p['p_setup'] and p['p_compute']
        computation_pattern = p['p_setup'] and not p['p_compute'] and not p['p_symbolic']
        calculation_shown = symbolic_start['correct'] > 0 or p['p_symbolic']
        calculated_at_start = symbolic_start['correct'] == symbolic_start['total']
        if setup_pattern and calculation_shown:
            label = SETUP
            support = 'To find a percentage of a quantity, write percentage/100 × quantity.'
        elif setup_pattern:
            observations.append('Only one calculation answer was correct, which is not enough to separate '
                                'a set-up difficulty from a wider one.')
        elif computation_pattern and not calculated_at_start:
            label = COMPUTATION
            support = 'Practise converting percentages to fractions and multiplying in small steps.'
        elif computation_pattern:
            observations.append('Both starting calculations were correct but the follow-up calculations were not, '
                                'so the evidence conflicts.')
        elif (not p['p_setup'] and not p['p_compute']
              and all(combined[f]['correct'] < combined[f]['total'] for f in FORMATS)):
            label = BROAD_DIFFICULTY
            support = ('Errors appeared in all four tested formats. Practise foundational percentage ideas: '
                       '“percent” means “out of 100”; start with 50% and 10%, then use percentage/100 × quantity. '
                       'The underlying cause is uncertain.')
            observations.append('At least one error in every format, including follow-ups: ' + ', '.join(
                f"{FORMAT_NAMES[f]} {combined[f]['correct']}/{combined[f]['total']}" for f in FORMATS) + '.')
        elif p['p_setup'] or p['p_compute']:
            observations.append('The follow-up answers were mixed or differed from the starting answers, '
                                'so no consistent pattern is identified.')
        else:
            observations.append('At least one format had no errors, so difficulty was not observed across all formats.')
    all_items = list(items) + probes
    evidence = [{'id': q.id, 'format': q.format, 'prompt': q.prompt,
                 'response': str((answers if q in items else probe_answers)[q.id]),
                 'correct': q.correct((answers if q in items else probe_answers)[q.id]),
                 'expected': q.expected, 'phase': 'baseline' if q in items else 'followup',
                 'integrity': {'family': q.family or ('wording-probe' if q.format == 'vocabulary' else 'percentage-' + q.format),
                               'concept': 'Percentage of a quantity' if q.format != 'vocabulary' else 'Vocabulary (not a maths score)',
                               'difficulty': 'Intended matched difficulty' if q in items else 'Follow-up (not calibrated)',
                               'verification': 'Exact rational answer key' if not q.choices else 'Authored choice key',
                               'review': 'Human review pending'}} for q in all_items]
    return {'route': branch, 'finding': label, 'baseline': scores(items, answers),
            'combined_math_scores': combined, 'observations': observations,
            'vocabulary': {'correct': int(p['p_vocab']), 'total': 1} if 'p_vocab' in p else None,
            'evidence': evidence, 'support': support,
            'limitation': 'Exploratory evidence only. Small item sample; reading, context, practice, attention and item difficulty may affect results. Thresholds are unvalidated.'}


def retest(finding):
    if finding in (WORDING_SIGNAL, FORMAT_GAP):
        return [item('r1', 'academic', 25, 320), item('r2', 'academic', 20, 750)]
    if finding in (SETUP, COMPUTATION):
        return [item('r1', 'symbolic', 25, 360), item('r2', 'symbolic', 20, 850)]
    if finding == BROAD_DIFFICULTY:
        return [item('r1', 'simple', 10, 350), item('r2', 'symbolic', 50, 180)]
    if finding == INCONCLUSIVE:
        return [item('r1', 'simple', 25, 320), item('r2', 'symbolic', 20, 750)]
    return []


def retest_summary(items, answers):
    _require(items, answers)
    return {'correct': sum(q.correct(answers[q.id]) for q in items), 'total': len(items),
            'note': 'Fresh practice responses; not proof of intervention effectiveness.'}


def pilot_baseline(group=0):
    """Four-group counterbalanced pilot; each format has each position and base once per block."""
    if type(group) is not int or group not in range(4):
        raise ValueError('Group must be 0–3')
    result = []
    for block, (rate, numbers) in enumerate(((20, [150,250,350,450]), (25,[120,160,200,240])), 1):
        order = [(group+i+(block-1)*2)%4 for i in (0,1,3,2)]
        for f in order:
            fmt = FORMATS[f]
            base = numbers[(f+group)%4]
            q = item(f'b{block}_{fmt}',fmt,rate,base)
            if fmt == 'hindi':
                q = Item(q.id,fmt,f'एक योगदान ₹{base} का {rate}% है। योगदान कितने रुपये का है?',q.expected, family=q.family, rate=q.rate, base=q.base)
            result.append(q)
    return result
