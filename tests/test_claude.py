"""Distribution contract; run the Claude CLI separately for actual discovery."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ClaudeCode(unittest.TestCase):
    def test_single_source(self):
        config = ROOT / '.claude-plugin'
        plugin = json.loads((config / 'plugin.json').read_text(encoding='utf-8'))
        market = json.loads((config / 'marketplace.json').read_text(encoding='utf-8'))
        self.assertEqual(len(market['plugins']), 1)
        entry = market['plugins'][0]
        self.assertEqual(entry['name'], plugin['name'])
        self.assertEqual((ROOT / entry['source']).resolve(), ROOT)
        self.assertEqual(plugin['skills'], ['./cylpeng/'])
        skill = ROOT / plugin['skills'][0] / 'SKILL.md'
        header = skill.read_text(encoding='utf-8').split('---', 2)[1].splitlines()
        self.assertIn('name: cylpeng', header)
        self.assertIn('version: ' + plugin['version'], header)
        for doc in ('README.md', 'README.ja.md'):
            body = (ROOT / doc).read_text(encoding='utf-8')
            self.assertIn('claude plugin marketplace add ./\n', body)
            self.assertIn(f"claude plugin install {plugin['name']}@{market['name']}", body)
            self.assertIn(f"/{plugin['name']}:cylpeng catchup", body)
            self.assertIn('.claude/skills/cylpeng/', body)
