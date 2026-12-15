"""Exercise the bundled writing tools outside the skill directory."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

WRITING = Path(__file__).resolve().parents[1] / 'cylpeng' / 'writing'
TEMPLATES = WRITING / 'templates'


class WritingTools(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def put(self, name, text):
        path = self.root / name
        path.write_text(text, encoding='utf-8')
        return path

    def tool(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, '-B', WRITING / 'scripts' / (name + '.py'), *args],
            cwd=self.root, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout

    def test_reference_distance_does_not_guess_a_referent(self):
        draft = self.put('excerpt.txt', 'The linewidth narrowed.\nThe temperature fell.\n\nThis difference persisted.')
        link = dict(at=3, term='This difference', to=1, quote='linewidth')

        def check(code=0):
            links = self.put('links.json', json.dumps([link]))
            return self.tool('reference_distance', draft, '--links', links, code=code)

        report = json.loads(check())
        self.assertEqual(report['scope'], 'locations_only')
        self.assertEqual(report['links'][0]['flag'], 'check_distance')
        link['quote'] = 'missing'
        check(code=2)
        link.pop('quote')
        link['to'] = None
        self.assertEqual(json.loads(check())['links'][0]['flag'], 'unresolved')

    def test_protection_is_literal_not_semantic(self):
        label = r'\ref{fig:a}(b)'
        before = self.put('before.tex', label + ' increased. % ' + label)
        for text, code in [(label + ' decreased.', 0), ('Panel b.', 1)]:
            after = self.put('after.tex', text)
            self.tool('check_protected', before, after, '--keep', label, code=code)

    def test_changed_evidence_marks_dependent_cards(self):
        source = TEMPLATES / 'argument-cards.json'
        report = self.root / 'review.html'
        result = self.tool('argument_cards', source, report)
        self.assertEqual(json.loads(result), {'cards': 7, 'review': []})
        original = report.read_bytes()
        self.tool('argument_cards', source, report, '--changed', 'error', code=2)
        self.assertEqual(report.read_bytes(), original)
        changed = self.tool('argument_cards', source, 'new.html', '--changed', 'error', code=1)
        self.assertCountEqual(json.loads(changed)['review'], ['goal', 'plan', 'error', 'answer'])

    @unittest.skipUnless(importlib.util.find_spec('yaml'), 'requires PyYAML')
    def test_term_audit_escapes_text_and_leaves_source_untouched(self):
        text = 'The line width changed. <script>alert(1)</script>'
        draft = self.put('draft.tex', text)
        args = (TEMPLATES / 'paper-dictionary.yml', draft, '-o', 'terms.html')
        self.tool('term_audit', *args)
        html = (self.root / 'terms.html').read_text(encoding='utf-8')
        self.assertIn('<mark>line width</mark>', html)
        self.assertNotIn('<script>alert(1)</script>', html)
        self.tool('term_audit', *args, code=2)
        self.assertEqual(draft.read_text(encoding='utf-8'), text)
