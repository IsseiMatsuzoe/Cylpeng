"""Search public physics literature, trace citations and export candidate records."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .vendor.imozuru import _core, biblio, chain, fetch, scholar
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vendor.imozuru import _core, biblio, chain, fetch, scholar


def log(root, name, record):
    _core.locked_append_jsonl(root / name, dict(at=datetime.now(timezone.utc).isoformat(), **record))


def search(args):
    report = scholar.search_databases(args.query, dbs=args.db.split(','), limit=args.limit,
                                      year_from=args.year_from, year_to=args.year_to,
                                      oa_only=args.oa_only, round_num=args.round)
    data = report.to_dict()
    data.pop('candidates')
    log(args.topic, 'queries.jsonl', dict(data, hits=report.per_db_hits, round=args.round))
    ok = sum(s == 'ok' for s in report.provider_statuses.values())
    if ok:
        data['catalogue_size'] = scholar.save_candidates(args.topic, report.candidates)
    return data, (0 if ok == len(report.dbs) else 3 if ok else 1)


def trace(args):
    key = args.identifier
    if args.direction == 'author':
        if not re.fullmatch(r'A[0-9]+', key):
            raise ValueError('confirm an OpenAlex author ID first')
        flt = 'author.id:' + key
    else:
        if not re.fullmatch(r'W[0-9]+|10\.[0-9]{4,9}/[^\s?#]+', key):
            raise ValueError('expected a bare DOI or OpenAlex work ID')
        work = chain.resolve(key)
        wid = work['id'].rsplit('/', 1)[-1]
        if not re.fullmatch(r'W[0-9]+', wid):
            raise ValueError('invalid work ID returned')
        if key.startswith('W') and key != wid:
            raise ValueError('different work ID returned')
        if key.startswith('10.') and fetch.normalize_doi(work.get('doi') or '') != key.lower():
            raise ValueError('different or missing DOI returned')
        flt = ('cited_by:' if args.direction == 'refs' else 'cites:') + wid
    reply = chain.get('/works', filter=flt, sort='cited_by_count:desc',
                      select=chain.FIELDS, **{'per-page': args.limit})
    hits = [chain.work_hit(w) for w in reply['results']]
    if None in hits:
        raise ValueError('invalid work metadata')
    data = dict(method='openalex', direction=args.direction, query=key, filter=flt,
                total=reply['meta']['count'], hits=hits, limit=args.limit, round=args.round)
    log(args.topic, 'queries.jsonl', data)
    return data, 0


def public_url(url):
    p = urlsplit(url)
    return (p.scheme == 'https' and p.hostname and p.port in (None, 443) and not p.query
            and not p.fragment and '@' not in p.netloc and not _core.is_pirate_host(url)
            and not _core.is_proxy_host(url) and not fetch.url_problem(url))


def retrieve(args):
    if not public_url(args.url):
        raise ValueError('expected a public, direct HTTPS document link without parameters')
    final = []
    body, kind = fetch.download(args.url, user_agent='Cylpeng/imozuru', retries=0,
                                redirect_guard=public_url, final_url_out=final)
    pdf = body.startswith(b'%PDF-')
    sources = args.topic / 'sources'
    if sources.is_symlink():
        raise ValueError('refusing linked source directory')
    sources.mkdir(exist_ok=True)
    # Key by both URL and bytes: a changed document never replaces prior evidence.
    key = hashlib.sha256(args.url.encode() + b'\0' + body).hexdigest()
    dest = sources / key
    if dest.exists() or dest.is_symlink():
        raise ValueError('snapshot already exists; inspect the existing source')
    with tempfile.TemporaryDirectory(dir=sources) as tmp:
        folder = Path(tmp).resolve()
        raw = folder / ('original.pdf' if pdf else 'original.html')
        raw.write_bytes(body)
        if pdf:
            text = fetch.pdf_to_text(raw)
            if not text.strip():
                raise ValueError('no PDF text; check pdftotext/pdfminer.six or image-only pages')
        elif 'html' in kind.lower():
            parser = fetch._TextExtractor(final[-1])
            parser.feed(fetch.decode_text(body, kind))
            parser.close()
            text = parser.text()
        else:
            raise ValueError('expected PDF or HTML')
        problem, _ = fetch.content_problem(text, is_pdf=pdf)
        if problem:
            raise ValueError('unverified content: ' + problem)
        extracted = folder / 'text.txt'
        extracted.write_bytes(text.encode('utf-8'))
        data = dict(url=args.url, final=final[-1], file=f'sources/{key}/text.txt',
                    sha256=hashlib.sha256(extracted.read_bytes()).hexdigest(),
                    original=raw.name, original_sha256=hashlib.sha256(body).hexdigest(),
                    scope='extracted text only; verify document identity and version')
        (folder / 'metadata.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
        folder.rename(dest)
    log(args.topic, 'fetch-log.jsonl', data)
    return data, 0


def export(args):
    source = args.topic / 'candidates.jsonl'
    if source.is_symlink():
        raise ValueError('refusing linked catalogue')
    rows = [json.loads(s) for s in source.read_text(encoding='utf-8').splitlines() if s.strip()]
    if not rows or not all(isinstance(r, dict) and str(r.get('title') or '').strip() for r in rows):
        raise ValueError('expected nonempty records with titles')
    for row in rows:
        row.pop('abstract', None)
    used = set()
    pairs = [(row, biblio.build_citation_key(row, used)) for row in rows]
    bib = '\n\n'.join(biblio.format_bibtex_entry(r, k) for r, k in pairs)
    ris = '\n\n'.join(biblio.format_ris_entry(r) for r, _ in pairs)
    args.out.mkdir(mode=0o700, exist_ok=False)
    for ext, text in [('bib', bib), ('ris', ris)]:
        (args.out / ('candidates.' + ext)).write_text(text + '\n', encoding='utf-8')
    return dict(records=len(rows), scope='candidate metadata, not verified citations'), 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for name, func in [('search', search), ('trace', trace), ('fetch', retrieve), ('export', export)]:
        p = commands.add_parser(name, allow_abbrev=False)
        p.set_defaults(func=func)
        p.add_argument('topic', type=Path, help='private working directory')
        if name in ('search', 'trace'):
            p.add_argument('--round', type=int, default=1)
            p.add_argument('--limit', type=int, default=10)
        if name == 'search':
            p.add_argument('query')
            p.add_argument('--db', default='crossref,openalex', help='comma separated: crossref,openalex,arxiv,s2')
            p.add_argument('--year-from', type=int)
            p.add_argument('--year-to', type=int)
            p.add_argument('--oa-only', action='store_true')
        elif name == 'trace':
            p.add_argument('direction', choices=['refs', 'cites', 'author'])
            p.add_argument('identifier')
        elif name == 'fetch':
            p.add_argument('url')
        else:
            p.add_argument('out', type=Path, help='new export directory')
    args = parser.parse_args()
    if hasattr(args, 'limit') and (not 1 <= args.limit <= 100 or args.round < 1):
        parser.error('expected limit 1..100 and positive round')
    try:
        if args.topic.is_symlink():
            raise ValueError('refusing linked topic')
        if args.action != 'export':
            args.topic.mkdir(mode=0o700, parents=True, exist_ok=True)
        data, code = args.func(args)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, fetch.UnsafeURL) as exc:
        if args.action in ('fetch', 'trace') and args.topic.is_dir() and not args.topic.is_symlink():
            name = 'fetch-log.jsonl' if args.action == 'fetch' else 'queries.jsonl'
            try:
                log(args.topic, name, dict(method=args.action, error=type(exc).__name__,
                    input_sha256=hashlib.sha256((getattr(args, 'url', '') or getattr(args, 'identifier', '')).encode()).hexdigest()))
            except (OSError, ValueError):
                print('log unavailable', file=sys.stderr)
        print('Unverified:', scholar.redact_free_text(exc), file=sys.stderr)
        return 1
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
