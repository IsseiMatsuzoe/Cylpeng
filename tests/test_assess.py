"""Test packaging and grading safeguards, not scientific judgments."""
import json
from pathlib import Path
import unittest

from development.compare import check_coverage, compare

ROOT = Path(__file__).resolve().parents[1]


class Assess(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / 'tests/assessment/cases.json').read_text(encoding='utf-8'))
        self.rows = [dict(id=c['id'], role=c['role'], before='fail' if c['role'] == 'target' else 'pass',
                          after='pass', evidence='synthetic grader fixture') for c in self.cases]

    def test_routes(self):
        for name in ('README.md', 'README.ja.md'):
            self.assertIn('[`/cylpeng assess`](cylpeng/assess/README.md)', (ROOT / name).read_text(encoding='utf-8'))
        guide = (ROOT / 'cylpeng/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('`assess`', guide)
        self.assertIn('](assess/README.md)', guide)
        self.assertNotIn('tests/assessment', guide)

    def test_full_suite(self):
        check_coverage(self.rows[::-1], self.cases)
        self.assertEqual(compare(self.rows)[1], 0)

    def test_silent_omission(self):
        reduced = self.rows[1:]
        self.assertEqual(compare(reduced)[1], 0)  # all roles still present
        with self.assertRaises(ValueError):
            check_coverage(reduced, self.cases)

    def test_wrong_role_or_extra(self):
        for row in (dict(self.rows[0], role='neighbor'), dict(self.rows[0], id='other')):
            with self.assertRaises(ValueError):
                check_coverage([row] + self.rows[1:], self.cases)

    def test_bad_suite(self):
        for bad in (self.cases[0], dict(self.cases[0], id='new', criterion=' ')):
            with self.assertRaises(ValueError):
                check_coverage(self.rows, self.cases + [bad])

    def test_evidence_gap_and_regression(self):
        self.rows[-1]['after'] = 'unknown'
        self.assertEqual(compare(self.rows)[1], 3)
        self.rows[0]['after'] = 'fail'
        self.assertEqual(compare(self.rows)[1], 1)
