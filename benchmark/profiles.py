"""SYNTHETIC student profiles. The probabilities are invented assumptions, not data.

`supported` lists the specific findings that would be a fair description of the
profile's built-in trait. Any other specific finding counts as a false positive.
INCONCLUSIVE is an abstention and is never a false positive.
"""
import random

from spec import FOLLOWUP_ROLES, FORMATS

CHOICE_ROLES = ('vocab', 'setup')


def _profile(description, supported, default=0.95, fatigue=0.0, **overrides):
    p = {role: default for role in FORMATS + FOLLOWUP_ROLES}
    for name, value in overrides.items():
        p[name] = value
    return {'description': description, 'supported': frozenset(supported), 'p': p, 'fatigue': fatigue}


PROFILES = {
    'proficient': _profile('Secure in all tested skills', {'NONE_OBSERVED'}, default=0.97),
    'careless': _profile('Secure, but slips on about 1 answer in 5', {'NONE_OBSERVED'}, default=0.80),
    'academic_wording': _profile('Only formal academic English is hard', {'FORMAT_GAP', 'WORDING'},
                                 academic=0.15, academic_followup=0.15, vocab=0.33),
    'hindi_reading': _profile('Only Hindi wording is hard (the product has no finding for this)', set(),
                              hindi=0.15),
    'setup_gap': _profile('Can calculate, cannot set up a word problem', {'SETUP'},
                          academic=0.10, simple=0.15, hindi=0.15, symbolic=0.90, simple_followup=0.15,
                          academic_followup=0.10, symbolic_followup=0.90, setup=0.33, compute=0.90),
    'computation_gap': _profile('Sets up correctly, cannot calculate', {'COMPUTATION'},
                                default=0.15, setup=0.90, vocab=0.90),
    'broad_difficulty': _profile('Percentages are hard in every format', {'BROAD'},
                                 default=0.10, setup=0.33, vocab=0.33),
    'fatigued': _profile('Secure, but accuracy falls with each later question', {'NONE_OBSERVED'},
                         default=0.98, fatigue=0.07),
}


def simulate(name, seed, trial, presented):
    """One synthetic student. `presented` is the group's baseline role order.

    Seeded per (seed, profile, trial), so adding a profile never changes another's draws.
    """
    profile = PROFILES[name]
    rng = random.Random(f'{seed}|{name}|{trial}')
    baseline = {f: [False, False] for f in FORMATS}
    for position, (fmt, index) in enumerate(presented):
        baseline[fmt][index] = rng.random() < profile['p'][fmt] - profile['fatigue'] * position
    followups = {}
    for offset, role in enumerate(FOLLOWUP_ROLES):
        chance = profile['p'][role] - profile['fatigue'] * (len(presented) + offset % 3)
        if role in CHOICE_ROLES:
            chance = max(chance, 1 / 3)  # three options: guessing is always possible
        followups[role] = rng.random() < chance
    return {f: tuple(v) for f, v in baseline.items()}, followups
