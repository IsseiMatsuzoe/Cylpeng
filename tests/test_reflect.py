"""Offline tests of maintainer decisions, not automated grading of model prose."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Decisions(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((ROOT / 'tests/fixtures/reflect-example.json').read_text(encoding='utf-8'))

    def check(self, code, data=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'grades.json'
            content = data if data is not None else json.dumps(self.rows)
            path.write_text(content, encoding='utf-8')
            p = subprocess.run([sys.executable, '-B', ROOT / 'development/compare.py', path],
                               cwd=tmp, capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            self.assertEqual(path.read_text(encoding='utf-8'), content)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            if code == 2:
                self.assertIn('error:', p.stderr)
                self.assertNotIn('Traceback', p.stderr)
                return
            return json.loads(p.stdout)

    def test_gain_with_controls(self):
        self.assertEqual(self.check(0)['fixed_targets'], ['versions'])

    def test_one_regression_blocks_even_with_uncertainty(self):
        self.rows[-1]['after'] = 'fail'
        self.rows[1]['before'] = 'unknown'
        self.assertEqual(self.check(1)['failed'], ['translation'])

    def test_no_gain_or_missing_evidence(self):
        self.rows[0]['before'] = 'pass'
        self.assertEqual(self.check(3)['decision'], 'inconclusive')
        self.rows[0]['before'] = 'fail'
        self.rows[2]['after'] = 'unknown'
        self.assertEqual(self.check(3)['uncertain'], ['datasets'])

    def test_missing_control(self):
        self.rows.pop()
        self.check(2)

    def test_invalid_or_ambiguous_grades(self):
        self.check(2, '[{"before":"pass","before":"fail"}]')
        self.check(2, '[]')
        for key, val in [('id', ' versions '), ('evidence', ' '), ('after', 'ok'), ('role', [])]:
            self.check(2, json.dumps(self.rows + [dict(self.rows[0], **{'id': 'extra', key: val})]))
