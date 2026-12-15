#!/usr/bin/env python3
"""Read a local paper dictionary and explicit UTF-8 files; write a NEW HTML concordance, never corrections."""
import argparse
from collections import defaultdict
from html import escape as esc
from pathlib import Path
import re


def dictionary(path):
    from importlib import import_module
    yaml = import_module('yaml')  # Optional dependency for this tool only.

    class Unique(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            keys = [k.value for k, _ in node.value]
            if any(k.tag != 'tag:yaml.org,2002:str' for k, _ in node.value) or len(set(keys)) != len(keys):
                raise ValueError('Invalid or duplicate YAML key')
            return super().construct_mapping(node, deep)

    try:
        data = yaml.load(path.read_text(encoding='utf-8'), Loader=Unique)
    except yaml.YAMLError as err:
        raise ValueError('Invalid YAML; quote TeX in single quotes') from err
    def string(x):
        return isinstance(x, str) and bool(x.strip()) and '\n' not in x and '\r' not in x
    if not isinstance(data, dict) or set(data) != {'paper', 'entries'} or not string(data['paper']):
        raise ValueError('Expected paper and entries')
    if not isinstance(data['entries'], list) or not data['entries']:
        raise ValueError('Expected a nonempty list of entries')
    fields = 'id kind status preferred meaning source scope'.split()
    ids = set()
    for i, e in enumerate(data['entries'], 1):
        if not isinstance(e, dict) or set(e) != set(fields + ['allowed', 'review']) or not all(string(e[k]) for k in fields):
            raise ValueError(f'Invalid fields in entry {i}')
        if e['id'] in ids or e['kind'] not in ('term', 'equation', 'symbol') or e['status'] not in ('approved', 'proposed'):
            raise ValueError(f'Duplicate id or invalid kind/status in entry {i}')
        ids.add(e['id'])
        forms = {e['preferred']}
        for key in ('allowed', 'review'):
            if not isinstance(e[key], list):
                raise ValueError(f'Expected {key} list in entry {i}')
            for form in e[key]:
                if not string(form) or form in forms:
                    raise ValueError(f'Invalid or repeated form in entry {i}')
                forms.add(form)
    return data


def pattern(form, kind):
    # TeX is literal. Do not conflate case, subscript, superscript or operator order.
    left = r'(?<![A-Za-z0-9_])' if form[0].isalnum() else ''
    if kind != 'term' and form[0].isalnum():
        left += r'(?<!\\)'
    right = r'(?![A-Za-z0-9_])' if form[-1].isalnum() else ''
    if kind != 'term':
        right += r"(?![_^'])"
    return left + re.escape(form) + right


def text_line(line, tex):
    if not tex:
        return line
    for m in re.finditer(r'(\\*)%', line):
        if len(m[1]) % 2 == 0:
            line = line[:m.end()-1]
            break
    return re.sub(r'\\(?:label|ref|eqref|cite|url)\{[^{}]*\}', lambda m: ' ' * len(m[0]), line)


def scan(data, paths):
    rules, owners, rows = [], defaultdict(set), defaultdict(list)
    for e in data['entries']:
        forms = {e['preferred']: 'preferred', **dict.fromkeys(e['allowed'], 'allowed'), **dict.fromkeys(e['review'], 'review')}
        for form in forms:
            owners[form].add(e['id'])
        rx = re.compile('|'.join(pattern(f, e['kind']) for f in sorted(forms, key=len, reverse=True)))
        rules.append((e['id'], forms, rx))
    for path in paths:
        for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            line = text_line(raw, path.suffix.lower() == '.tex')
            for key, forms, rx in rules:
                for match in rx.finditer(line):
                    form = match[0]
                    tag = 'collision' if len(owners[form]) > 1 else forms[form]
                    a, b = match.span()
                    rows[key].append((tag, f'{path}:{n}:{a+1}', raw[max(0,a-85):a], form, raw[b:b+85]))
    return rows


HEAD = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Terms, symbols and equations</title><style>
body{font:16px/1.65 system-ui,sans-serif;color:#192f3c;background:#f4f6f7;margin:0 auto;max-width:860px;padding:clamp(12px,4vw,36px);overflow-wrap:anywhere}h1{font-size:1.55rem;line-height:1.35}h2{font-size:1.12rem;margin:.3em 0}small,.muted{color:#45606e}section{background:white;border:1px solid #d7e1e6;border-radius:12px;padding:1em;margin:1em 0}summary{cursor:pointer;font-weight:600}code{white-space:pre-wrap;font-size:.94em}mark{background:#ffdf9d;color:#362500}b{color:#8f490a}p{margin:.5em 0}li{padding:.45em 0}ul{padding-left:1.3em}header{border-top:4px solid #216b6d}details{border-top:1px solid #dfe6e8;margin-top:1em;padding-top:.65em}</style><body>'''


def render(data, paths, rows):
    labels = {'preferred':'Preferred', 'allowed':'Allowed', 'review':'Review', 'collision':'Multiple entries'}
    isflag = lambda r: r[0] in ('review', 'collision')
    total = sum(isflag(r) for group in rows.values() for r in group)
    out = [HEAD, '<header><p>Terms, symbols and equations</p><h1>'+esc(data['paper'])+'</h1></header>',
           f'<p><b>Review: {total}</b> · {len(data["entries"])} entries · {len(paths)} files</p>',
           '<p>Compare each occurrence with its definition. Counts include matches per entry, so one occurrence can appear more than once. Check unlisted variants, meaning and scope by hand.</p>',
           '<small>'+esc(' / '.join(map(str, paths)))+'</small>']
    for e in data['entries']:
        state = 'Approved' if e['status'] == 'approved' else 'Proposed'
        out.append('<section><small>'+esc(e['kind']+' · '+state+' · '+e['id'])+'</small><h2><code>'+esc(e['preferred'])+'</code></h2><p>'+esc(e['meaning'])+'</p>')
        out.append('<p class="muted">'+esc(e['source']+' ｜ '+e['scope'])+'</p>')
        for k, title in [('allowed', 'Allowed'), ('review', 'Review candidates')]:
            if e[k]:
                out.append('<p>'+title+'：<code>'+esc(' / '.join(e[k]))+'</code></p>')
        hits = rows.get(e['id'], [])
        for flag in (True, False):
            group = [r for r in hits if isflag(r) == flag]
            if not group:
                continue
            out.append(('<details open><summary>Review' if flag else '<details><summary>Preferred and allowed')+f' {len(group)} matches</summary><ul>')
            for tag, loc, left, word, right in group:
                out.append('<li><small>'+esc(labels[tag]+' · '+loc)+'</small><br><code>'+esc(left)+'<mark>'+esc(word)+'</mark>'+esc(right)+'</code></li>')
            out.append('</ul></details>')
        if not hits:
            out.append('<p>No listed forms found</p>')
        out.append('</section>')
    return '\n'.join(out)+'</body></html>\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dictionary', type=Path)
    p.add_argument('files', nargs='+', type=Path)
    p.add_argument('-o', '--output', required=True, type=Path)
    args = p.parse_args()
    try:
        if args.output.suffix.lower() != '.html' or len({f.resolve() for f in args.files}) != len(args.files):
            p.error('Choose a new .html output and distinct input files')
        data = dictionary(args.dictionary)
        rows = scan(data, args.files)
        page = render(data, args.files, rows)
        with args.output.open('x', encoding='utf-8') as f:
            f.write(page)
        print(args.output)
    except ImportError:
        p.error('PyYAML not available: review manually using the paper dictionary')
    except (ValueError, OSError) as err:
        p.error(str(err))


if __name__ == '__main__':
    main()
