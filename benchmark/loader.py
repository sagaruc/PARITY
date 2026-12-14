"""Load and strictly validate scenario files. Scenario text is data; nothing is executed."""
import json
import re
from pathlib import Path

from spec import FINDINGS, FOLLOWUP_ROLES, FORMATS

SCHEMA = 'parity-benchmark-scenarios/1'
BASES = ('documented_rules', 'independent_judgement')
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_.\-]{0,63}$')  # also keeps CSV cells formula-safe


class ScenarioError(ValueError):
    pass


def _bit(value):
    if value in (0, 1, '0', '1') and not isinstance(value, float):
        return bool(int(value))
    raise ScenarioError(f'response must be 0 or 1, got {value!r}')


def _codes(value, field, allow_empty=False):
    codes = [value] if isinstance(value, str) else value
    if not isinstance(codes, list) or (not codes and not allow_empty) or any(c not in FINDINGS for c in codes):
        raise ScenarioError(f'{field} must use these codes: {", ".join(FINDINGS)}')
    return codes


def _scenario(raw):
    allowed = {'id', 'description', 'group', 'baseline', 'followups', 'expected', 'must_not', 'basis', 'rationale'}
    if not isinstance(raw, dict) or set(raw) - allowed:
        raise ScenarioError(f'unknown fields: {sorted(set(raw) - allowed) if isinstance(raw, dict) else raw!r}')
    if not isinstance(raw.get('id'), str) or not NAME.match(raw['id']):
        raise ScenarioError('id must start with a letter and use letters, digits, _ . -')
    baseline = raw.get('baseline')
    if not isinstance(baseline, dict) or set(baseline) != set(FORMATS):
        raise ScenarioError(f'baseline needs exactly: {", ".join(FORMATS)}')
    parsed = {}
    for fmt, pair in baseline.items():
        if not isinstance(pair, str) or len(pair) != 2:
            raise ScenarioError(f'baseline.{fmt} must be two characters such as "10"')
        parsed[fmt] = (_bit(pair[0]), _bit(pair[1]))
    followups = raw.get('followups', {})
    if not isinstance(followups, dict) or set(followups) - set(FOLLOWUP_ROLES):
        raise ScenarioError(f'followups may use only: {", ".join(FOLLOWUP_ROLES)}')
    group = raw.get('group', 'all')
    if group != 'all' and (type(group) is not int or group not in range(4)):
        raise ScenarioError('group must be 0, 1, 2, 3 or "all"')
    if raw.get('basis') not in BASES:
        raise ScenarioError(f'basis must be one of: {", ".join(BASES)}')
    return {'id': raw['id'], 'groups': range(4) if group == 'all' else [group], 'baseline': parsed,
            'followups': {k: _bit(v) for k, v in followups.items()},
            'expected': _codes(raw.get('expected'), 'expected'),
            'must_not': _codes(raw.get('must_not', []), 'must_not', allow_empty=True),
            'basis': raw['basis']}


def load_file(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if not isinstance(data, dict) or data.get('schema') != SCHEMA:
            raise ScenarioError(f'schema must be "{SCHEMA}"')
        if data.get('synthetic') is not True:
            raise ScenarioError('file must declare "synthetic": true; real student data is not accepted')
        source = data.get('source')
        if not isinstance(source, str) or not NAME.match(source):
            raise ScenarioError('source must be a short name such as VISION or ULTRON')
        if not isinstance(data.get('scenarios'), list):
            raise ScenarioError('scenarios must be a list')
        scenarios = [dict(_scenario(raw), source=source) for raw in data['scenarios']]
        ids = [s['id'] for s in scenarios]
        if len(ids) != len(set(ids)):
            raise ScenarioError('scenario ids must be unique within a file')
        return scenarios
    except (OSError, UnicodeError, json.JSONDecodeError, ScenarioError, RecursionError) as e:
        raise ScenarioError(f'{Path(path).name}: {e}') from None


def load_directory(directory):
    """All *.json files below `directory`, in a stable order. Duplicate source+id is an error."""
    scenarios = [s for path in sorted(Path(directory).rglob('*.json')) for s in load_file(path)]
    keys = [(s['source'], s['id']) for s in scenarios]
    if len(keys) != len(set(keys)):
        raise ScenarioError('the same source and id appear in more than one file')
    return scenarios
