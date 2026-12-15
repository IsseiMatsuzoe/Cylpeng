"""Offline fixtures for the bundled literature workflow; never contact providers."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from cylpeng.literature import papers as p


class Papers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        block = patch('socket.getaddrinfo', side_effect=AssertionError('unexpected DNS'))
        block.start()
        self.addCleanup(block.stop)

    def cli(self, action, *args, code=0):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(sys, 'argv', ['papers.py', action, str(self.root), *map(str, args)]), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            result = p.main()
        self.assertEqual(result, code, stderr.getvalue() + stdout.getvalue())
        return json.loads(stdout.getvalue()) if stdout.getvalue() else None

    def rows(self, name='candidates'):
        return [json.loads(s) for s in (self.root / (name + '.jsonl')).read_text(encoding='utf8').splitlines()]

    def test_four_providers_two_distinct_dois_and_repeat(self):
        title = 'A & B experiment'
        first = {'DOI': '10.1234/test(1)', 'title': [title], 'type': 'journal-article',
                 'container-title': ['Example'], 'published': {'date-parts': [[2020]]}}
        inputs = [json.dumps(x).encode() for x in [
            {'message': {'items': [first, dict(first, DOI='10.1234/erratum')]}},
            {'results': [{'id': 'https://openalex.org/W1', 'title': title, 'doi': first['DOI']}]},
            {'data': [{'paperId': 'abcd', 'title': title, 'externalIds': {'DOI': first['DOI']}}]}]]
        atom = (b'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:a="http://arxiv.org/schemas/atom">'
                b'<entry><id>http://arxiv.org/abs/2001.12345v1</id><title>A &amp; B experiment</title>'
                b'<a:doi>10.1234/test(1)</a:doi></entry></feed>')
        for version in (b'v1', b'v2'):
            with patch.object(p.scholar._ScholarTransport, 'get_bytes', side_effect=inputs + [atom.replace(b'v1', version)]):
                result = self.cli('search', 'experiment', '--db', 'crossref,openalex,s2,arxiv')
            self.assertEqual(result['dedup']['raw_total'], 5)
            self.assertEqual(result['catalogue_size'], 2)
        rows = {r['doi']: r for r in self.rows()}
        self.assertEqual(set(rows), {'10.1234/test(1)', '10.1234/erratum'})
        self.assertEqual(len(rows[first['DOI']]['version_urls']), 2)
        self.assertEqual(len(self.rows('queries')), 2)
        out = self.root / 'export'
        self.cli('export', out)
        bib = (out / 'candidates.bib').read_text(encoding='utf8')
        self.assertIn(r'A \& B', bib)
        self.assertEqual(bib.count('@article{'), 2)
        self.assertEqual((out / 'candidates.ris').read_text(encoding='utf8').count('TY  - JOUR'), 2)
        self.cli('export', out, code=1)

    def test_failed_provider_is_not_zero_hits(self):
        with patch.object(p.scholar._ScholarTransport, 'get_bytes', side_effect=[b'{"message":{"items":[]}}', TimeoutError()]):
            result = self.cli('search', 'example', code=3)
        self.assertEqual(result['provider_statuses'], {'crossref': 'ok', 'openalex': 'error'})
        with patch.object(p.scholar._ScholarTransport, 'get_bytes', return_value=b'{}'):
            self.cli('search', 'example', '--db', 's2', code=1)
        self.assertEqual(self.rows('queries')[-1]['provider_statuses'], {'s2': 'error'})

    def test_trace_direction_and_identity(self):
        for mode, flt in [('refs', 'cited_by:W7'), ('cites', 'cites:W7'), ('author', 'author.id:A7')]:
            with patch.object(p.chain, 'resolve', return_value={'id': 'W7'}), \
                    patch.object(p.chain, 'get', return_value={'meta': {'count': 0}, 'results': []}) as get:
                self.cli('trace', mode, 'A7' if mode == 'author' else 'W7')
                self.assertEqual(get.call_args.kwargs['filter'], flt)
        with patch.object(p.chain, 'resolve', return_value={'id': 'W8'}):
            self.cli('trace', 'refs', 'W7', code=1)
        self.cli('trace', 'author', 'A name', code=1)

    def test_source_hash_and_no_overwrite(self):
        url = 'https://example.org/paper'
        def get(url, **kwargs):
            kwargs['final_url_out'].append(url)
            return b'<main>' + b'Controlled data. ' * 300 + b'</main>', 'text/html'
        with patch.object(p.fetch, 'resolve', return_value=['93.184.216.34']), patch.object(p.fetch, 'download', get):
            record = self.cli('fetch', url)
            self.cli('fetch', url, code=1)
        text = (self.root / record['file']).read_bytes()
        self.assertEqual(hashlib.sha256(text).hexdigest(), record['sha256'])
        self.assertEqual(len(self.rows('fetch-log')), 2)

    def test_private_and_parameterized_urls_rejected(self):
        with patch.object(p.fetch, 'resolve', return_value=['127.0.0.1']), patch.object(p.fetch, 'download') as net:
            for url in ['https://localhost/', 'https://example.org/?token=secret', 'file:///tmp/file']:
                self.cli('fetch', url, code=1)
            net.assert_not_called()
        self.assertNotIn('secret', str(self.rows('fetch-log')))

    def test_non_journal_is_not_exported_as_article(self):
        row = dict(title='Chapter', venue='Book', publication_type='book-chapter')
        self.assertTrue(p.biblio.format_bibtex_entry(row, 'example').startswith('@misc{'))
        self.assertTrue(p.biblio.format_ris_entry(row).startswith('TY  - GEN'))

    def test_doi_suffix_punctuation_is_not_silently_removed(self):
        for suffix in ('.', '/', ')'):
            plain = '10.1234/abc'
            self.assertNotEqual(p._core.doi_key(plain), p._core.doi_key(plain + suffix))
            self.assertEqual(p.fetch.normalize_doi(plain + suffix), plain + suffix)

    def test_license_travels_with_skill(self):
        folder = Path(p.__file__).parent / 'vendor/imozuru'
        notice = (folder / 'LICENSE').read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(hashlib.sha256(notice).hexdigest(),
                         '6cb8cc064f163d233449e415d0faa33758d315c05dc724354a0c149eeb167342')
        for name in ('scholar', 'fetch', 'chain', 'biblio', '_core'):
            self.assertIn('Copyright (c) 2026 MaryCache', (folder / (name + '.py')).read_text(encoding='utf8'))
