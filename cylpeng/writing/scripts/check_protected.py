"""Compare explicit, unique literals in two UTF-8 TeX excerpts; never write inputs."""
import argparse
import json
import re
from pathlib import Path


UNSUPPORTED = re.compile(r"\\(?:input|include|verb|catcode|def|gdef|newcommand|renewcommand|begin\{(?:verbatim\*?|lstlisting|minted)\})(?![A-Za-z@])")


def visible(text):
    # Mask normal TeX comments in place. Newlines/character offsets stay stable.
    return re.sub(r"(\\.)|%[^\n]*", lambda m: m[0] if m[1] else ' ' * len(m[0]), text)


def spots(text, literal):
    return [(m.start(), 1 + text.count('\n', 0, m.start()))
            for m in re.finditer(re.escape(literal), text)]


def check(before, after, keep):
    if not keep or any(not x.strip() for x in keep) or len(keep) != len(set(keep)):
        raise ValueError('supply distinct, nonblank --keep literals')
    left, right = map(visible, (before, after))
    for name, text in [('before', left), ('after', right)]:
        hit = UNSUPPORTED.search(text)
        if hit:
            raise ValueError(f'{name}: unsupported syntax at line {1 + text.count(chr(10), 0, hit.start())}: {hit[0]}')
    rows, a, b = [], [], []
    for i, literal in enumerate(keep):
        old, new = spots(left, literal), spots(right, literal)
        if len(old) != 1:
            raise ValueError(f'expected one source occurrence, found {len(old)}: {literal!r}')
        a.append((old[0][0], i))
        b.extend((pos, i) for pos, _ in new)
        rows.append({'literal': literal, 'before_line': old[0][1], 'after_lines': [line for _, line in new]})
    same = [i for _, i in sorted(a)] == [i for _, i in sorted(b)]
    return {'status': 'same_literals_and_order' if same else 'difference', 'checked': rows}, 0 if same else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('before', type=Path)
    p.add_argument('after', type=Path)
    p.add_argument('--keep', required=True, action='append', help='exact unique literal in original excerpt; repeatable')
    args = p.parse_args()
    try:
        result, code = check(args.before.read_text(encoding='utf-8'), args.after.read_text(encoding='utf-8'), args.keep)
    except (ValueError, OSError) as exc:
        result, code = {'status': 'not_checked', 'reason': str(exc)}, 2
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
