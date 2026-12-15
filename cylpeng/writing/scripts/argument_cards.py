"""Check declared dependencies in reading order; render an offline review, not a proof."""
import argparse
from collections import deque
from graphlib import CycleError, TopologicalSorter
from html import escape
import json
from pathlib import Path
import re
import sys


LABELS = dict(question='Question', preview='Preview', definition='Definition', assumption='Assumption',
              evidence='Evidence', claim='Claim')
FIELDS = {'id', 'at', 'kind', 'text', 'needs', 'related', 'why', 'source',
          'target', 'answers', 'gap', 'repair'}
ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]*')


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON key')
    return obj


def validate(doc):
    if not isinstance(doc, dict) or set(doc) != {'title', 'cards'}:
        raise ValueError('expected title and cards')
    if not isinstance(doc['title'], str) or not doc['title'].strip():
        raise ValueError('expected nonempty title')
    if not isinstance(doc['cards'], list) or not doc['cards']:
        raise ValueError('expected nonempty cards array')
    cards = {}
    for i, c in enumerate(doc['cards'], 1):
        if not isinstance(c, dict) or set(c) - FIELDS:
            raise ValueError(f'card {i}: invalid fields')
        for k in set(c) - {'needs', 'related'}:
            if not isinstance(c[k], str):
                raise ValueError(f'card {i}: expected text in {k}')
        key = c.get('id', '')
        if not ID.fullmatch(key) or key in cards:
            raise ValueError(f'card {i}: invalid or duplicate id')
        if c.get('kind') not in LABELS or not all(c.get(f, '').strip() for f in ('text', 'at')):
            raise ValueError(f'{key}: expected kind, at and text')
        for f in ('related', 'needs'):
            refs = c.get(f, [])
            if (not isinstance(refs, list) or
                    not all(isinstance(r, str) and ID.fullmatch(r) for r in refs) or
                    len(set(refs)) != len(refs)):
                raise ValueError(f'{key}: expected distinct ids in {f}')
        for f, kind in [('answers', 'claim'), ('target', 'preview')]:
            if f in c and (c['kind'] != kind or not ID.fullmatch(c[f])):
                raise ValueError(f'{key}: invalid {f}')
        cards[key] = c
    return cards


def check(doc, changed=()):
    cards = validate(doc)
    pos = {k: i for i, k in enumerate(cards, 1)}
    if set(changed) - cards.keys():
        raise ValueError('unknown --changed id')
    issues = {k: [] for k in cards}
    users = {k: [] for k in cards}
    graph = {}
    seen_question = False
    for key, c in cards.items():
        flag = issues[key].append
        kind = c['kind']
        if c.get('gap', '').strip():
            flag('Reader note: ' + c['gap'])
        if key in changed:
            flag('Changed premise. Recheck this card.')
        needs = c.get('needs', [])
        graph[key] = []
        for dep in needs:
            if dep not in cards:
                flag('Unknown premise: ' + dep)
                continue
            graph[key].append(dep)
            users[dep].append(key)
            if cards[dep]['kind'] in ('question', 'preview'):
                flag('A question or preview is not evidence: ' + dep)
            if pos[dep] >= pos[key]:
                flag('Premise not yet introduced: ' + dep)
        if kind == 'evidence' and not c.get('source', '').strip():
            flag('Missing evidence location')
        if kind == 'question':
            seen_question = True
        if kind == 'claim':
            if not needs:
                flag('No premises specified')
            if not c.get('why', '').strip():
                flag('Explain how the premises support the claim')
            q = c.get('answers')
            if q and (q not in cards or cards[q]['kind'] != 'question' or pos[q] >= pos[key]):
                flag('No preceding question for this answer: ' + q)
            if q and q in changed:
                flag('Check against the revised question: ' + q)
            if not q and not seen_question:
                flag('Check the preceding question or purpose')
        if kind == 'preview':
            t = c.get('target')
            if not t or t not in cards or cards[t]['kind'] != 'claim' or pos[t] <= pos[key]:
                flag('Preview has no subsequent claim')

    # Never give an unknown id to TopologicalSorter: it would create a root.
    pending = graph.copy()
    while True:
        try:
            list(TopologicalSorter(pending).static_order())
            break
        except CycleError as exc:
            loop = exc.args[1]
            for k in loop[:-1]:
                issues[k].append('Cycle: ' + ' → '.join(loop))
                pending[k] = []

    # A flaw in one premise blocks every conclusion that needs it, not adjacent text.
    queue = deque(k for k in cards if issues[k])
    while queue:
        dep = queue.popleft()
        for k in users[dep]:
            if not issues[k]:
                queue.append(k)
            issues[k].append('Recheck dependency: ' + dep)
    resolved = {}
    for k, c in cards.items():
        if c.get('answers') and not issues[k]:
            resolved.setdefault(c['answers'], k)
    for k, c in cards.items():
        if c['kind'] == 'question' and k not in resolved:
            issues[k].append('No answer in this excerpt')
        if c['kind'] == 'preview' and c.get('target') in cards and issues[c['target']]:
            issues[k].append('Recheck the previewed claim: ' + c['target'])
    return cards, issues, users, resolved


STYLE = '''
*{box-sizing:border-box}body{margin:0;background:#f6f6f2;color:#1a303b;
font:15px/1.68 system-ui,sans-serif;overflow-wrap:anywhere}main{max-width:850px;margin:auto;padding:24px clamp(12px,4vw,36px)}
header{padding-bottom:16px;border-bottom:1px solid #ccd8d9}h1{font-size:clamp(21px,4vw,30px);line-height:1.4;margin:6px 0 12px}
small,summary,.meta,footer{font-size:13px;color:#506472}small{font-weight:bold;letter-spacing:.11em;color:#10695e}
p{margin:6px 0}a{color:#095b76;text-underline-offset:3px}a:focus-visible,summary:focus-visible{outline:2px solid #33789e}
nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}nav a,.tag,.warn{font-size:13px;border-radius:6px;padding:3px 9px;font-weight:600;background:#e0efea;color:#0b5d4d}
nav a{text-decoration:none}nav a:hover{outline:1px solid}nav a.bad,.warn{background:#ffebd9;color:#8c390b}
section{border-left:2px solid #c5d4d5;margin:20px 0 12px 14px;padding-left:23px}
article{border:1px solid #d3dedf;border-radius:12px;background:white;padding:14px 18px;position:relative;margin-bottom:14px;scroll-margin:1em;break-inside:avoid}
article:target{outline:2px solid #22728b;outline-offset:2px}article.bad{border-color:#d99c68}
.num{position:absolute;left:-39px;top:15px;background:#284756;color:white;font-size:12px;line-height:28px;width:28px;border-radius:50%;text-align:center;font-weight:bold}
.bad .num{background:#a54816}.meta{display:flex;gap:6px 10px;align-items:center;flex-wrap:wrap}.meta b{margin-left:auto;font-family:monospace}
.question .tag,.preview .tag{background:#e9e7fa;color:#4e4686}.claim .tag{background:#e1eef9;color:#17527c}
h2{font-size:17px;font-weight:600;line-height:1.55;margin:10px 0}dl{margin:6px 0;font-size:14px}dt{float:left;color:#536a76}dd{margin:4px 0 4px 6em}dd a,details a{display:inline-block;margin-right:8px}
.notice,.fix{border-left:3px solid #c86826;background:#fff3e8;padding:6px 10px;color:#83340b;font-size:14px}
.fix{background:#edf5f2;border-color:#35846d;color:#155046}summary{cursor:pointer;padding:3px 0}details{border-top:1px solid #e6eded;margin-top:10px;padding-top:5px;font-size:14px}
footer{margin-top:20px}@media(max-width:480px){article{padding:12px}dt{float:none}dd{margin:0 0 6px}h2{font-size:16px}}
@media print{body{background:white}main{padding:0}a{color:inherit}}
'''


def render(doc, changed=()):
    cards, issues, users, resolved = check(doc, changed)
    index = {k: f'{i:02d}' for i, k in enumerate(cards, 1)}
    flagged = [k for k in cards if issues[k]]
    title = escape(doc['title'])

    def links(keys):
        return ' '.join(f'<a href="#c-{k}">{index[k]} {k}</a>' if k in cards
                        else escape(k) + ' (unknown)' for k in keys) or 'none'

    parts = [f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{title}</title><style>{STYLE}</style></head><body><main>
<header id="top"><small>Argument review in reading order</small><h1>{title}</h1>
<p>{len(cards)} cards · {len(flagged)} to review</p><nav aria-label="Jump to a card">''']
    for k, c in cards.items():
        badge = ' class="bad"' if issues[k] else ''
        mark = ' !' if issues[k] else ''
        parts.append(f'<a{badge} href="#c-{k}">{index[k]} {LABELS[c["kind"]]}{mark}</a>')
    parts.append('</nav>')
    if flagged:
        parts.append('<p class="meta">Review cards: ' + links(flagged) + '</p>')
    parts.append('</header><section aria-label="Claims and evidence">')
    ready, open_q = [], []
    for k, c in cards.items():
        kind = c['kind']
        state = ' bad' if issues[k] else ''
        warning = '<span class="warn">Review</span>' if issues[k] else ''
        parts.append(f'''<article id="c-{k}" class="{kind}{state}">
<span class="num">{index[k]}</span><div class="meta"><span class="tag">{LABELS[kind]}</span>
{escape(c['at'])} {warning}<b>{k}</b></div><h2>{escape(c['text'])}</h2><dl>''')
        for label, refs in [('Premises', c.get('needs')), ('Question answered', [c['answers']] if 'answers' in c else []),
                            ('Answer', [resolved[k]] if k in resolved else []),
                            ('Preview target', [c['target']] if 'target' in c else [])]:
            if refs:
                parts.append(f'<dt>{label}</dt><dd>{links(refs)}</dd>')
        for label, field in [('Source', 'source'), ('Reason', 'why')]:
            if c.get(field):
                parts.append(f'<dt>{label}</dt><dd>{escape(c[field])}</dd>')
        if users[k]:
            parts.append(f'<dt>Used by</dt><dd>{links(users[k])}</dd>')
        if c.get('related'):
            parts.append(f'<dt>Related only</dt><dd>{links(c["related"])}</dd>')
        parts.append('</dl>')
        for flag in issues[k]:
            parts.append(f'<p class="notice">{escape(flag)}</p>')
        if c.get('repair'):
            parts.append(f'<p class="fix">Suggested edit: {escape(c["repair"])}</p>')
        parts.append(f'''<details><summary>Earlier premises: {len(ready)} · Open questions: {len(open_q)}</summary>
<p>Earlier premises: {links(ready)}</p><p>Open questions: {links(open_q)}</p></details></article>''')
        if kind == 'question':
            open_q.append(k)
        elif kind != 'preview' and not issues[k]:
            ready.append(k)
            if c.get('answers') in open_q:
                open_q.remove(c['answers'])
    parts.append('</section><footer><a href="#top">All cards ↑</a> Reader notes come from the reviewer. The checks trace dependencies, not the validity of the inference.</footer></main></body></html>')
    return '\n'.join(parts), flagged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--changed', action='append', default=[], metavar='ID')
    args = parser.parse_args()
    try:
        doc = json.loads(args.input.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
        html, flagged = render(doc, args.changed)
        data = html.encode('utf-8')
        with args.output.open('xb') as out:
            out.write(data)
    except (ValueError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps({'cards': len(doc['cards']), 'review': flagged}, ensure_ascii=False))
    return int(bool(flagged))


if __name__ == '__main__':
    sys.exit(main())
