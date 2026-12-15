"""Python 3.10+, stdlib. Public DOI lookup or local evidence checks."""
import argparse, hashlib, json, re, sys
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote

def doi(s):
    d=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',s.strip().lower())
    if not re.fullmatch(r'10\.\d{4,9}/\S+',d) or any(p in ('.','..') for p in d.split('/')): raise ValueError('invalid DOI input')
    return d

def lookup(s):
    d=doi(s); u='https://api.crossref.org/works/'+quote(d,safe='/')
    with urlopen(u,timeout=15) as r: x=json.load(r)['message']
    if doi(x['DOI'])!=d: raise ValueError('different DOI returned')
    return dict(source=u,doi=d,title=x.get('title'),authors=x.get('author'),published=x.get('published'),updates=x.get('update-to'),scope='metadata only')

def check(path):
    root=path.resolve().parent; rows=json.loads(path.read_text(encoding='utf8')); seen={}; problems=[]; warnings=[]
    if not isinstance(rows,list) or not rows: raise ValueError('expected nonempty array')
    for i,r in enumerate(rows,1):
        if not isinstance(r,dict) or not all(isinstance(r.get(k),str) and r[k].strip() for k in ('key','version','claim','file','quote','locator','sha256')): raise ValueError(f'row {i}: missing evidence')
        if r.get('doi'): ident=doi(r['doi'])
        else:
            ident=r['arxiv'].removeprefix('arXiv:')
            if not re.fullmatch(r'(?:\d{4}\.\d{4,5}|[\w.-]+/\d{7})v[1-9]\d*',ident): raise ValueError(f'row {i}: need versioned arXiv ID')
            if not ident.endswith(r['version']) or not re.fullmatch('v[1-9][0-9]*',r['version']): raise ValueError(f'row {i}: version conflict')
        group=ident if r.get('doi') else ident.rsplit('v',1)[0]
        if group in seen: warnings.append([seen[group],i,'same identifier family; inspect versions, do not merge'])
        seen[group]=i
        p=(root/r['file']).resolve()
        if not p.is_relative_to(root) or not p.is_file(): raise ValueError(f'row {i}: invalid source')
        data=p.read_bytes(); lines=data.decode('utf8').replace('\r\n','\n').split('\n'); n=r['line']  # PDF form feeds are not LF line breaks
        if hashlib.sha256(data).hexdigest()!=r['sha256']: problems.append([i,'source changed'])
        if type(n)!=int or not 1<=n<=len(lines) or r['quote'] not in lines[n-1]: problems.append([i,'quote or line mismatch'])
    return dict(rows=len(rows),problems=problems,warnings=warnings,scope='local bytes and single-line substring only; identity, context and support NOT verified')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=['public-doi','check']);a.add_argument('value');args=a.parse_args()
    try: out=lookup(args.value) if args.mode=='public-doi' else check(Path(args.value))
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as e:
        print('UNVERIFIED:',e,file=sys.stderr);sys.exit(2)
    print(json.dumps(out,ensure_ascii=False,indent=2));sys.exit(1 if out.get('problems') else 0)
