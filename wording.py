"""Student-facing wording for a finished assessment. Display only: it never changes a finding.

Each summary separates what was observed from what it might mean, and says how
much evidence that reading rests on.
"""
from engine import (BROAD_DIFFICULTY, COMPUTATION, FORMAT_GAP, FORMAT_NAMES, FORMATS, INCONCLUSIVE,
                    NO_DIFFICULTY, SETUP, WORDING_SIGNAL)

NOT_CONFIRMED = 'This is one possible reading, not confirmed: '

# finding -> (title, possible reading, what it rests on)
TEXT = {
    NO_DIFFICULTY: (
        'All starting questions correct',
        'No errors appeared in this short set. This does not show mastery of percentages.',
        'Eight questions on one skill.'),
    SETUP: (
        'Worth checking: writing the calculation',
        NOT_CONFIRMED + 'choosing how to write a percentage calculation may be harder for you than doing it.',
        'This rests on one missed three-choice question about setting up the calculation. A single slip or a '
        'misread option could produce it.'),
    COMPUTATION: (
        'Worth checking: carrying out the calculation',
        NOT_CONFIRMED + 'you may be able to write the calculation but find working it out harder.',
        'The part about being able to write it rests on one correct answer to a three-choice question. A guess '
        'is right about one time in three, so the difficulty could be wider than calculating.'),
    FORMAT_GAP: (
        'More errors in the formal-English questions',
        NOT_CONFIRMED + 'the formal wording may have played a part. The cause is uncertain.',
        'Three formal-English questions compared with seven others. Attention, chance or the particular '
        'numbers could also explain it.'),
    WORDING_SIGNAL: (
        'Worth checking: the phrase “amounts to”',
        NOT_CONFIRMED + 'the formal wording may have made those questions harder.',
        'Three formal-English questions and one three-choice vocabulary question.'),
    BROAD_DIFFICULTY: (
        'Errors in every question format',
        'Practising the basic idea of percentage may help. These answers cannot show why the errors happened.',
        'A short set of questions. Language, the maths itself, guessing, tiredness or unfamiliarity could all '
        'contribute.'),
    INCONCLUSIVE: (
        'No clear pattern yet',
        'These answers do not point to one explanation. That is a normal result for a short assessment.',
        'Too little consistent evidence to say more.'),
}


def _mark(correct):
    return 'correct' if correct else 'not correct'


def summarise(report):
    title, reading, basis = TEXT[report['finding']]
    start = report['baseline']
    observed = [f"Starting questions: {sum(start[f]['correct'] for f in FORMATS)} of "
                f"{sum(start[f]['total'] for f in FORMATS)} correct.",
                'Including follow-ups: ' + ', '.join(
                    f"{FORMAT_NAMES[f]} {report['combined_math_scores'][f]['correct']} of "
                    f"{report['combined_math_scores'][f]['total']}" for f in FORMATS) + '.']
    answers = {e['id']: e['correct'] for e in report['evidence']}
    if 'p_setup' in answers:
        observed.append(f"Setting-up question (three choices): {_mark(answers['p_setup'])}.")
        observed.append(f"Calculation follow-ups: {answers['p_compute'] + answers['p_symbolic']} of 2 correct.")
    if 'p_vocab' in answers:
        observed.append(f"“Amounts to” meaning question (three choices): {_mark(answers['p_vocab'])}.")
    return {'title': title, 'observed': observed, 'reading': reading, 'basis': basis}
