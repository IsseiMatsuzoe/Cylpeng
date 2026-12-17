"""Offline checks of the distributed files, not a test of model behavior."""
import cmath
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'cylpeng'


def text(path):
    return path.read_text(encoding='utf-8')


class Distribution(unittest.TestCase):
    def test_routes(self):
        for module in ('literature', 'writing', 'coding', 'verification', 'context', 'reflect'):
            rel = module + '/README.md'
            self.assertIn('](' + rel, text(SKILL / 'SKILL.md'))
            self.assertIn('](cylpeng/' + rel, text(ROOT / 'README.md'))
            self.assertTrue(text(SKILL / rel).startswith('# '))

    def test_research_conversation_routes(self):
        for name in ('reframe', 'catchup'):
            path = name + '/README.md'
            self.assertIn('](' + path + ')', text(SKILL / 'SKILL.md'))
            self.assertIn('`' + name + '`', text(SKILL / 'SKILL.md'))
            self.assertIn('/pstack/skills/', text(SKILL / path))
            for doc in ('README.md', 'README.ja.md'):
                self.assertIn(f'[`/cylpeng {name}`](cylpeng/{path})', text(ROOT / doc))

    def test_links_and_headings(self):
        for doc in [ROOT / 'README.md', ROOT / 'README.ja.md', *SKILL.rglob('*.md'),
                    *(ROOT / 'development').glob('*.md'), *(ROOT / 'tests').rglob('*.md')]:
            for url in re.findall(r'\]\(([^)]+)\)', text(doc)):
                if url.startswith(('http://', 'https://')):
                    continue
                name, _, anchor = url.partition('#')
                target = (doc.parent / name).resolve() if name else doc
                self.assertTrue(target.is_relative_to(SKILL if doc.is_relative_to(SKILL) else ROOT))
                self.assertTrue(target.is_dir() if name.endswith("/") else target.is_file(), (doc, url))
                if anchor:
                    headings = re.findall(r'^#+ (.+)$', text(target), re.M)
                    slugs = [re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')
                             for title in headings]
                    self.assertIn(anchor, slugs, (doc, url))

    def test_language_boundary(self):
        guide = text(SKILL / 'SKILL.md')
        self.assertIn('references/ja.md', guide)
        self.assertIn('README.ja.md', text(ROOT / 'README.md'))
        self.assertIn('[English](README.md)', text(ROOT / 'README.ja.md'))
        japanese = re.compile(r'[ぁ-ヿ一-鿿]')
        self.assertRegex(text(SKILL / 'references/ja.md'), japanese)
        for doc in SKILL.rglob('*.md'):
            if doc != SKILL / 'references/ja.md':
                self.assertNotRegex(text(doc), japanese, str(doc))

    def test_pooled_rate_in_guide(self):
        code = text(SKILL / 'coding/README.md').split('```python\n')[1].split('```')[0]
        scope: dict = {'__builtins__': {'int': int, 'type': type, 'ValueError': ValueError}}
        exec(code, scope)
        rate = scope['pooled_rate']
        self.assertEqual(rate([(1, 1), (0, 9)]), 0.1)
        self.assertEqual(rate([(0, 0), (2, 2)]), 1)
        self.assertEqual(rate([(0, 4)]), 0)
        for invalid in ([], [(0, 0)], [(2, 1)], [(-1, 2)], [(True, 1)], [(0, 1.5)]):
            with self.assertRaises(ValueError):
                rate(invalid)

    def test_frequency_and_sign_controls(self):
        # Independent state amplitudes, not the cosine expression in the guide.
        for factor, x, y in ((1, 0, 1), (2, -1, 0), (-1, 0, -1)):
            u = cmath.exp(-1j * factor * math.pi / 4) / math.sqrt(2)
            v = u.conjugate()
            self.assertAlmostEqual(abs(u)**2 + abs(v)**2, 1)
            self.assertAlmostEqual(2 * (u.conjugate() * v).real, x)
            self.assertAlmostEqual(2 * (u.conjugate() * v).imag, y)


class CheckSensitivity(unittest.TestCase):
    def test_rotation_faults(self):
        # Quarter turn: oracle from geometry, candidate from state amplitudes.
        def checks(factor):
            u = cmath.exp(-1j * factor * math.pi / 4) / math.sqrt(2)
            v = u.conjugate()
            coherence = 2 * u.conjugate() * v
            measured = (abs(u)**2 + abs(v)**2, coherence.real, coherence.imag)
            return tuple(abs(x - y) < 1e-12 for x, y in zip(measured, (1, 0, 1)))

        self.assertEqual(checks(1), (True, True, True))
        self.assertEqual(checks(-1), (True, True, False))
        self.assertEqual(checks(2), (True, False, False))


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        raw = b'heading\r\npage\fresult\n'
        (self.root / 'source.txt').write_bytes(raw)
        self.row = dict(key='demo', version='v1', arxiv='0000.00001v1', claim='illustration',
                        file='source.txt', locator='example', line=2, quote='result',
                        sha256=hashlib.sha256(raw).hexdigest())

    def check_cli(self, expected, **changes):
        path = self.root / 'evidence.json'
        path.write_text(json.dumps([self.row | changes]), encoding='utf-8')
        r = subprocess.run([sys.executable, '-B', SKILL / 'scripts/lit.py', 'check', path],
                           capture_output=True, text=True, timeout=10)
        self.assertEqual(r.returncode, expected, r.stderr + r.stdout)
        return r.stdout

    def test_form_feed(self):
        self.check_cli(0)

    def test_swapped_excerpt(self):
        self.assertIn('quote or line mismatch', self.check_cli(1, quote='heading'))

    def test_changed_bytes(self):
        self.assertIn('source changed', self.check_cli(1, sha256='0' * 64))

    def test_wrong_version(self):
        self.check_cli(2, version='v2')

    def test_claim_not_certified(self):
        self.assertIn('support NOT verified', self.check_cli(0, claim='opposite claim'))
