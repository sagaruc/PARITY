import argparse
import sys
from pprint import pprint
from engine import baseline, route, followups, evaluate, retest, retest_summary


def main():
    # Hindi prompts crash a redirected Windows console (cp1252) without this.
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser()
    parser.add_argument('--simulate', action='store_true', help='Run fictional example, not real user evidence')
    parser.add_argument('--mixed', action='store_true', help='Replay the mixed follow-up scenario (fictional responses)')
    parser.add_argument('--seed', type=int, default=42, help='Question ordering and number assignment seed')
    args = parser.parse_args()
    questions = baseline(args.seed)
    if args.simulate or args.mixed:
        print('SIMULATED EXAMPLE — not real student data')
        responses = {q.id: '0' if q.format == 'academic' else q.expected for q in questions}
    else:
        print('PARITY: answer each question with a number (or letter for choices).')
        responses = {q.id: input(q.prompt + '\n> ') for q in questions}
    probes = followups(route(questions, responses))
    if args.simulate or args.mixed:
        probe_responses = {q.id: ('B' if q.id == 'p_vocab' else '0' if q.format == 'academic' else q.expected) for q in probes}
    else:
        probe_responses = {q.id: input(q.prompt + '\n> ') for q in probes}
    if args.mixed:
        probe_responses['p_academic'] = '110'
    report = evaluate(questions, responses, probe_responses)
    pprint(report, sort_dicts=False)
    fresh = retest(report['finding'])
    if fresh:
        print('\nPractice support:', report['support'])
        answers = {q.id: q.expected if (args.simulate or args.mixed) else input(q.prompt + '\n> ') for q in fresh}
        pprint(retest_summary(fresh, answers))

if __name__ == '__main__':
    main()
