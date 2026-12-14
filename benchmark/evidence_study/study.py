"""Compare candidate evidence rules.   python benchmark/evidence_study/study.py

Profile rates are EXACT expectations (every response pattern weighted by its
probability), so differences between rules are not sampling noise. All data SYNTHETIC.
"""
import collections
import hashlib
import itertools
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import spec  # noqa: E402
from adapter import Engine  # noqa: E402
from candidates import RULES  # noqa: E402
from profiles import CHOICE_ROLES, PROFILES  # noqa: E402
from run import NOTICE, classify  # noqa: E402

# Fixed before the first run. A candidate is recommendable only if, on the holdout profiles,
# mean wrong-specific findings for struggling profiles fall AND no profile loses more than
# MAX_LOSS of its supported findings AND no legitimate scenario is newly lost.
MAX_LOSS = 0.05
STRUGGLING = ('broad', 'computation', 'setup')
ROLES = spec.FOLLOWUP_ROLES + ('setup_2',)


def holdout():
    data = json.loads((HERE / 'holdout.json').read_text(encoding='utf-8'))
    profiles = {}
    for name, p in data['profiles'].items():
        chances = dict.fromkeys(spec.FORMATS + spec.FOLLOWUP_ROLES, p['default'])
        chances.update(p['overrides'])
        profiles[name] = {'p': chances, 'fatigue': 0.0, 'supported': frozenset(p['supported'])}
    return profiles, data['scenarios']


def chance_table(profile, presented, correlation):
    """Per-response probabilities, matching profiles.simulate (tested)."""
    baseline = {}
    for position, (fmt, index) in enumerate(presented):
        baseline[fmt, index] = min(1, max(0, profile['p'][fmt] - profile['fatigue'] * position))
    follow = {}
    for offset, role in enumerate(spec.FOLLOWUP_ROLES):
        chance = profile['p'][role] - profile['fatigue'] * (len(presented) + offset % 3)
        follow[role] = min(1, max(1 / 3 if role in CHOICE_ROLES else 0, chance))
    s = follow['setup']
    # correlation 0: second setup item independent; 1: always the same result as the first.
    second = {True: s + correlation * (1 - s), False: s - correlation * s}
    return baseline, follow, second


def _weight(p, right):
    return p if right else 1 - p


def exact_outcomes(profile, groups, rule, correlation=0.0):
    totals = collections.Counter()
    for presented in groups:
        base_p, follow_p, second = chance_table(profile, presented, correlation)
        for bits in itertools.product((False, True), repeat=8):
            baseline = {f: (bits[2 * i], bits[2 * i + 1]) for i, f in enumerate(spec.FORMATS)}
            weight = 1.0
            for (fmt, index), p in base_p.items():
                weight *= _weight(p, baseline[fmt][index])
            if not weight:
                continue
            roles = spec.required_followups(baseline)
            if 'setup' in roles:
                roles = roles + ('setup_2',)
            for values in itertools.product((False, True), repeat=len(roles)):
                followups = dict(zip(roles, values))
                w = weight
                for role, right in followups.items():
                    w *= _weight(second[followups['setup']] if role == 'setup_2' else follow_p[role], right)
                totals[classify(rule(baseline, followups), profile['supported'])] += w / len(groups)
    return {k: round(totals[k], 4) for k in ('supported', 'false_positive', 'missed', 'abstained')}


def run_scenarios(scenarios, rule):
    failed = {}
    for s in scenarios:
        baseline = {f: (v[0] == '1', v[1] == '1') for f, v in s['baseline'].items()}
        followups = {r: bool(s['followups'][r]) for r in ROLES}
        actual = rule(baseline, followups)
        if actual not in s['accept'] or actual in s['must_not']:
            failed[s['id']] = {'category': s['category'], 'actual': actual, 'accept': s['accept']}
    return failed


def struggling_mean(rows):
    values = [r['false_positive'] for n, r in rows.items() if n.startswith(STRUGGLING)]
    return sum(values) / len(values)


def study(engine):
    groups = [engine.presented_roles(g) for g in range(4)]
    fresh_profiles, scenarios = holdout()
    out = {'notice': NOTICE, 'engine_sha256': engine.sha256, 'rules': {},
           'frozen': {n: hashlib.sha256((HERE / n).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                      for n in ('candidates.py', 'holdout.json')}}
    for name, rule in RULES.items():
        out['rules'][name] = {
            'development': {p: exact_outcomes(v, groups, rule) for p, v in PROFILES.items()},
            'holdout': {p: exact_outcomes(v, groups, rule) for p, v in fresh_profiles.items()},
            'scenarios_failed': run_scenarios(scenarios, rule),
            'correlated': {str(c): {p: exact_outcomes(v, groups, rule, c)
                                    for p, v in fresh_profiles.items() if p.startswith(('broad', 'computation', 'setup'))}
                           for c in (0.5, 1.0)}}
    now = out['rules']['current']
    legit = {s['id'] for s in scenarios if s['category'] == 'legitimate'}
    for name, r in out['rules'].items():
        losses = {p: round(now['holdout'][p]['supported'] - v['supported'], 4) for p, v in r['holdout'].items()}
        lost = sorted((set(r['scenarios_failed']) - set(now['scenarios_failed'])) & legit)
        r['verdict'] = {'struggling_wrong_specific': round(struggling_mean(r['holdout']), 4),
                        'largest_supported_loss': max(losses.values()), 'newly_lost_legitimate': lost,
                        'meets_criterion': bool(struggling_mean(r['holdout']) < struggling_mean(now['holdout'])
                                                and max(losses.values()) <= MAX_LOSS and not lost)}
    out['scenario_count'] = len(scenarios)
    return out


def tables(out):
    lines = [f"> **{out['notice']}**", '']
    for split, title in (('holdout', 'Fresh holdout profiles'), ('development', 'Original profiles')):
        lines += [f'### {title}: supported / wrong specific (%)', '',
                  '| Profile | ' + ' | '.join(RULES) + ' |', '|---' * (len(RULES) + 1) + '|']
        for p in out['rules']['current'][split]:
            cells = [f"{r[split][p]['supported'] * 100:.1f} / {r[split][p]['false_positive'] * 100:.1f}"
                     for r in out['rules'].values()]
            lines.append(f'| {p} | ' + ' | '.join(cells) + ' |')
        lines.append('')
    lines += ['### If the second setup answer copies the first (holdout, supported / wrong specific %)', '',
              '| Profile | correlation | current | B_confirm_computation | C_confirm_both |', '|---|---|---|---|---|']
    for c in ('0.5', '1.0'):
        for p in out['rules']['current']['correlated'][c]:
            cells = [f"{out['rules'][n]['correlated'][c][p]['supported'] * 100:.1f} / "
                     f"{out['rules'][n]['correlated'][c][p]['false_positive'] * 100:.1f}"
                     for n in ('current', 'B_confirm_computation', 'C_confirm_both')]
            lines.append(f'| {p} | {c} | ' + ' | '.join(cells) + ' |')
    lines += ['', f"### Holdout scenarios ({out['scenario_count']}) not met", '']
    for name, r in out['rules'].items():
        items = ', '.join(f"{k} (got {v['actual']})" for k, v in r['scenarios_failed'].items()) or 'none'
        lines.append(f'- **{name}**: {items}')
    lines += ['', '### Pre-set criterion', '',
              '| Rule | Mean wrong specific, struggling | Largest supported loss | Newly lost legitimate | Meets |',
              '|---|---|---|---|---|']
    for name, r in out['rules'].items():
        v = r['verdict']
        lines.append(f"| {name} | {v['struggling_wrong_specific']:.1%} | {v['largest_supported_loss']:.1%} | "
                     f"{', '.join(v['newly_lost_legitimate']) or 'none'} | {'yes' if v['meets_criterion'] else 'no'} |")
    return '\n'.join(lines) + '\n'


def main():
    out = study(Engine(HERE.parents[1]))
    results = HERE / 'results'
    results.mkdir(exist_ok=True)
    (results / 'study.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    (results / 'tables.md').write_text(tables(out), encoding='utf-8')
    print(tables(out))


if __name__ == '__main__':
    main()
