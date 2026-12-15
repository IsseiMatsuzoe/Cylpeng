"""Index one sentence per line; measure reader-selected references, never rewrite.

Blank lines delimit paragraphs. Markdown headings delimit sections. IDs start
at 1 and count sentences, not physical lines. No external dependencies.
"""
import argparse
import json
from pathlib import Path
import re


# Suggestions only: ordinary technical terms may match and novel phrases may not.
CUES = re.compile(
    r'\b(?:(?:this|that|these|those|such(?: an?)?|the same|the corresponding)'
    r'(?: (?:effects?|results?|improvements?|changes?|differences?|values?|conditions?|'
    r'approaches?|methods?|schemes?|process(?:es)?|settings?|cases?|quantities|quantity|'
    r'corrections?|parameters?|gains?|enhancements?|behavior|performance|procedure))?'
    r'|it|they|them|the former|the latter|better|worse|performance|optimization|correction)\b'
    r'|(?:これら?|それら?|このような|そのような|この|その|こうした|同じ|同様の|対応する)'
    r'(?:条件|比較|結果|変化|改善|差|低下|効果|操作|補正|手法|値|量|設定|性能|方法)?'
    r'|前者|後者|補正後|最適化|性能|改善|同条件', re.IGNORECASE)


def index_text(text):
    rows = []
    section, paragraph, start = 0, 0, True
    for line_no, raw in enumerate(text.splitlines(), 1):
        sentence = raw.strip()
        if not sentence:
            start = True
            continue
        if re.match(r'^#{1,6}\s+', sentence):
            section += 1
            start = True
            continue
        if start:
            paragraph += 1
            start = False
        rows.append(dict(id=len(rows)+1, line=line_no, paragraph=paragraph,
                         section=section, text=sentence,
                         cues=[{'term': m[0], 'column': m.start()+1}
                               for m in CUES.finditer(sentence)]))
    if not rows:
        raise ValueError('no sentences in excerpt')
    return rows


def locate(rows, number, phrase):
    if type(number) is not int or not 1 <= number <= len(rows):
        raise ValueError('invalid sentence ID: %r' % (number,))
    if not isinstance(phrase, str) or not phrase.strip():
        raise ValueError('expected a nonempty, exact phrase at sentence %d' % number)
    row = rows[number-1]
    text = row['text']
    offset = text.find(phrase)
    if offset < 0 or text.rfind(phrase) != offset:
        raise ValueError('missing or ambiguous phrase at sentence %d' % number)
    return row, offset


def measure(rows, item):
    if not isinstance(item, dict) or set(item) not in (
            {'at', 'term', 'to'}, {'at', 'term', 'to', 'quote'}):
        raise ValueError('expected at, term, to and (for a known referent) quote')
    use, u = locate(rows, item['at'], item['term'])
    if item['to'] is None:
        if item.get('quote') is not None:
            raise ValueError('omit quote when to is null')
        return dict(item, flag='unresolved', between=None, paragraph_breaks=None,
                    section_change=None)
    source, s = locate(rows, item['to'], item.get('quote'))
    delta = use['id'] - source['id']
    if delta == 0 and not (s+len(item['quote']) <= u or u+len(item['term']) <= s):
        raise ValueError('the use and its source overlap')
    between = max(0, abs(delta)-1)
    breaks = abs(use['paragraph'] - source['paragraph'])
    cross = use['section'] != source['section']
    if delta < 0 or (delta == 0 and s > u):
        flag = 'forward'
    elif between or breaks or cross:
        flag = 'check_distance'
    else:
        flag = 'local'
    return dict(item, between=between, paragraph_breaks=breaks,
                section_change=cross, flag=flag)


def analyze(text, links=None):
    rows = index_text(text)
    if links is None:
        return {'sentences': rows, 'scope': 'candidate_cues_only'}
    if not isinstance(links, list) or not links:
        raise ValueError('expected a nonempty array of links')
    return {'scope': 'locations_only', 'links': [measure(rows, link) for link in links]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('excerpt', type=Path)
    parser.add_argument('--links', type=Path, help='JSON array of at, term, to, quote')
    args = parser.parse_args()
    try:
        text = args.excerpt.read_text(encoding='utf-8-sig')
        links = None
        if args.links is not None:
            links = json.loads(args.links.read_text(encoding='utf-8-sig'))
            if links is None:
                raise ValueError('links file is null; expected an array')
        result = analyze(text, links)
    except (OSError, ValueError) as exc:
        print(json.dumps({'scope': 'not_checked', 'error': str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
