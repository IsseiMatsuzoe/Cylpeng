"""Summarize independently graded paired outcomes. Never edit or publish."""
import argparse
import json
from pathlib import Path

ROLES = {'target', 'countercase', 'transfer', 'neighbor'}
OUTCOMES = {'pass', 'fail', 'unknown'}
FIELDS = {'id', 'role', 'before', 'after', 'evidence'}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate field: {key}')
        result[key] = value
    return result


def compare(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError('expected a nonempty array')
    ids, roles = set(), set()
    blocked, unknown, gains = [], [], []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != FIELDS or not all(
                isinstance(v, str) and v.strip() for v in row.values()):
            raise ValueError(f'row {i}: expected nonblank id, role, before, after, evidence')
        key, role = row['id'].strip(), row['role']
        if key in ids or role not in ROLES or not {row['before'], row['after']} <= OUTCOMES:
            raise ValueError(f'row {i}: duplicate ID, unknown role or invalid outcome')
        ids.add(key)
        roles.add(role)
        if row['after'] == 'fail':
            blocked.append(key)
        elif 'unknown' in (row['before'], row['after']):
            unknown.append(key)
        elif role == 'target' and row['before'] == 'fail':
            gains.append(key)
    if roles != ROLES:
        raise ValueError('missing roles: ' + ', '.join(sorted(ROLES - roles)))
    if blocked:
        decision, code = 'blocked', 1
    elif unknown or not gains:
        decision, code = 'inconclusive', 3
    else:
        decision, code = 'supported_for_cases', 0
    return dict(decision=decision, failed=blocked, uncertain=unknown, fixed_targets=gains), code


def check_coverage(rows, cases):
    """Require the named suite, not just a representative of each role."""
    if not isinstance(cases, list) or not cases:
        raise ValueError('empty or invalid suite')
    expected = {}
    for case in cases:
        if (not isinstance(case, dict) or not all(
                isinstance(case.get(k), str) and case[k].strip()
                for k in ('id', 'role', 'prompt', 'criterion')) or
                case['role'] not in ROLES or case['id'].strip() in expected):
            raise ValueError('invalid or duplicate case')
        expected[case['id'].strip()] = case['role']
    actual = {row['id'].strip(): row['role'] for row in rows}
    if expected != actual:
        diff = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
        raise ValueError('missing, extra or misclassified cases: ' + ', '.join(diff))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matrix', type=Path)
    parser.add_argument('--suite', type=Path, help='Require all named cases and roles')
    args = parser.parse_args()
    try:
        rows = json.loads(args.matrix.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
        result, code = compare(rows)
        if args.suite:
            cases = json.loads(args.suite.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
            check_coverage(rows, cases)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
