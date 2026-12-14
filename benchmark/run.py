"""PARITY benchmark runner.   python benchmark/run.py --seed 2026 --trials 1000

Exit code 0: engine matches the documented rules and rule-based scenarios.
Exit code 1: a conformance defect or rule-based scenario failure.
Exit code 2: a scenario file or production item could not be read.
False-positive rates and judgement disagreements are measurements; they never fail the run.
"""
import argparse
import collections
import csv
import itertools
import json
import platform
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import spec  # noqa: E402
from adapter import BenchmarkError, Engine  # noqa: E402
from loader import ScenarioError, load_directory  # noqa: E402
from profiles import PROFILES, simulate  # noqa: E402

LABEL = 'SYNTHETIC'
NOTICE = ('SYNTHETIC BENCHMARK DATA. No real students. These results describe rule behaviour under '
          'invented assumptions; they are not evidence of diagnostic accuracy.')
MAX_LISTED = 50


def conformance(engine):
    """Every right/wrong pattern, in every group, against the oracle."""
    checked, failures = 0, []
    for bits in itertools.product((False, True), repeat=8):
        baseline = {f: (bits[2 * i], bits[2 * i + 1]) for i, f in enumerate(spec.FORMATS)}
        roles = spec.required_followups(baseline)
        for values in itertools.product((False, True), repeat=len(roles)):
            followups = dict(zip(roles, values))
            expected = spec.expected_finding(baseline, followups)
            for group in range(4):
                checked += 1
                try:
                    actual, defects = engine.run(group, baseline, followups)
                except BenchmarkError as e:
                    actual, defects = 'ERROR', [str(e)]
                if actual != expected or defects:
                    failures.append({'group': group, 'baseline': _bits(baseline), 'followups': _bits(followups),
                                     'expected': expected, 'actual': actual, 'defects': defects})
    return {'checked': checked, 'failed': len(failures), 'examples': failures[:MAX_LISTED]}


def _bits(pattern):
    return {k: ''.join('1' if x else '0' for x in v) if isinstance(v, tuple) else int(v)
            for k, v in pattern.items()}


def classify(finding, supported):
    """How a finding relates to a synthetic profile's built-in trait."""
    if finding == 'INCONCLUSIVE':
        return 'abstained'
    if finding in supported:
        return 'supported'
    if finding == 'NONE_OBSERVED':
        return 'missed'  # the trait is a difficulty, but none was reported
    return 'false_positive'


def run_profiles(engine, seed, trials):
    rows, summary = [], {}
    presented = [engine.presented_roles(g) for g in range(4)]
    for name, profile in PROFILES.items():
        outcomes, findings = collections.Counter(), collections.Counter()
        for trial in range(trials):
            group = trial % 4
            baseline, followups = simulate(name, seed, trial, presented[group])
            roles = spec.required_followups(baseline)
            expected = spec.expected_finding(baseline, followups)
            actual, defects = engine.run(group, baseline, followups)
            outcome = classify(actual, profile['supported'])
            outcomes[outcome] += 1
            findings[actual] += 1
            rows.append({'data_label': LABEL, 'profile': name, 'trial': trial, 'group': group,
                         **{f'baseline_{k}': v for k, v in _bits(baseline).items()},
                         'followups': ';'.join(f'{r}={int(followups[r])}' for r in roles),
                         'expected': expected, 'actual': actual,
                         'matches_rules': int(actual == expected and not defects), 'outcome': outcome})
        summary[name] = {
            'description': profile['description'], 'supported': sorted(profile['supported']), 'trials': trials,
            'rates': {k: round(outcomes[k] / trials, 4)
                      for k in ('supported', 'false_positive', 'missed', 'abstained')},
            'findings': dict(sorted(findings.items())),
            'rule_mismatches': sum(1 for r in rows if r['profile'] == name and not r['matches_rules'])}
    return rows, summary


def run_scenarios(engine, scenarios):
    results = []
    for s in scenarios:
        for group in s['groups']:
            try:
                actual, defects = engine.run(group, s['baseline'], s['followups'])
                rules = spec.expected_finding(s['baseline'], s['followups'])
            except (BenchmarkError, KeyError) as e:
                results.append({'data_label': LABEL, 'source': s['source'], 'id': s['id'], 'group': group,
                                'basis': s['basis'], 'expected': '|'.join(s['expected']), 'rules_say': 'ERROR',
                                'actual': 'ERROR', 'status': 'error', 'false_positive': 0, 'detail': str(e)})
                continue
            forbidden = actual in s['must_not']
            if actual in s['expected'] and not forbidden and not defects:
                status = 'pass'
            elif s['basis'] == 'documented_rules':
                status = 'fail'
            else:
                status = 'disagreement'
            results.append({'data_label': LABEL, 'source': s['source'], 'id': s['id'], 'group': group,
                            'basis': s['basis'], 'expected': '|'.join(s['expected']), 'rules_say': rules,
                            'actual': actual, 'status': status, 'false_positive': int(forbidden),
                            'detail': '; '.join(defects)})
    return results


def markdown(report):
    c, m = report['conformance'], report['meta']
    lines = ['# PARITY benchmark report', '', f'> **{NOTICE}**', '',
             f"Seed `{m['seed']}`, {m['trials']} synthetic students per profile. "
             f"Engine `{m['engine_sha256'][:12]}`. Spec {m['spec_version']}. Python {m['python']}.", '',
             '## Conformance with the documented rules', '',
             f"{c['checked']} exhaustive evaluations, **{c['failed']} failures**.", '',
             '## Synthetic profiles', '',
             '| Profile | Supported | False positive | Missed | Abstained |', '|---|---|---|---|---|']
    for name, s in report['profiles'].items():
        r = s['rates']
        lines.append(f"| {name} | {r['supported']:.1%} | {r['false_positive']:.1%} | {r['missed']:.1%} "
                     f"| {r['abstained']:.1%} |")
    lines += ['', 'False positive: a specific finding that does not describe the invented trait. '
                  'Missed: "no difficulty" for a profile that has one. Abstained: "inconclusive".', '',
              '## Scenarios', '', '| Source | Basis | Pass | Fail | Disagreement | Error | Forbidden finding |',
              '|---|---|---|---|---|---|---|']
    grouped = collections.defaultdict(collections.Counter)
    for r in report['scenarios']:
        g = grouped[(r['source'], r['basis'])]
        g[r['status']] += 1
        g['forbidden'] += r['false_positive']
    for (source, basis), g in sorted(grouped.items()):
        lines.append(f"| {source} | {basis} | {g['pass']} | {g['fail']} | {g['disagreement']} | {g['error']} "
                     f"| {g['forbidden']} |")
    bad = [r for r in report['scenarios'] if r['status'] != 'pass']
    if bad:
        lines += ['', '### Not passing', '']
        lines += [f"- {r['source']}/{r['id']} (group {r['group']}): expected {r['expected']}, got {r['actual']} "
                  f"[{r['status']}]" for r in bad[:MAX_LISTED]]
    return '\n'.join(lines) + '\n'


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        if not rows:
            f.write('data_label\n')
            return
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Benchmark the PARITY assessment engine on synthetic data.')
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--trials', type=int, default=1000, help='synthetic students per profile')
    parser.add_argument('--engine-dir', type=Path, default=HERE.parent, help='folder containing engine.py')
    parser.add_argument('--scenarios', type=Path, default=HERE / 'scenarios')
    parser.add_argument('--out', type=Path, default=HERE / 'results')
    args = parser.parse_args(argv)
    if args.trials < 1:
        parser.error('--trials must be at least 1')
    try:
        engine = Engine(args.engine_dir)
        scenarios = load_directory(args.scenarios)
        rows, summary = run_profiles(engine, args.seed, args.trials)
    except (ScenarioError, BenchmarkError, OSError) as e:
        print(f'BENCHMARK ERROR: {e}', file=sys.stderr)
        return 2
    report = {'notice': NOTICE, 'data_label': LABEL,
              'meta': {'seed': args.seed, 'trials': args.trials, 'engine_sha256': engine.sha256,
                       'spec_version': spec.SPEC_VERSION, 'python': platform.python_version()},
              'conformance': conformance(engine), 'profiles': summary,
              'scenarios': run_scenarios(engine, scenarios)}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'results.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n',
                                           encoding='utf-8')
    (args.out / 'report.md').write_text(markdown(report), encoding='utf-8')
    write_csv(args.out / 'synthetic_trials.csv', rows)
    write_csv(args.out / 'scenario_results.csv', report['scenarios'])
    statuses = collections.Counter(r['status'] for r in report['scenarios'])
    mismatches = sum(s['rule_mismatches'] for s in summary.values())
    print(NOTICE)
    print(f"Conformance: {report['conformance']['failed']} failures in {report['conformance']['checked']}")
    print(f'Scenario runs: {dict(statuses)}')
    print(f'Results written to {args.out}')
    if statuses['error']:
        return 2
    return 1 if report['conformance']['failed'] or statuses['fail'] or mismatches else 0


if __name__ == '__main__':
    sys.exit(main())
