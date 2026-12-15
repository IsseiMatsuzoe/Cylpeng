# Adapted from imozuru, Copyright (c) 2026 MaryCache. MIT; see LICENSE and UPSTREAM.md.
import json
import re
import urllib.parse
import urllib.request
from . import _core
API = "https://api.openalex.org"
WORK_ID = re.compile(r"W\d+")
AUTHOR_ID = re.compile(r"A\d+")
FIELDS = "id,display_name,publication_year,cited_by_count,doi,best_oa_location"
MAX_BYTES = 20_000_000

class _SameOrigin(urllib.request.HTTPRedirectHandler):
    """転送は API と同じ場所（https://api.openalex.org）の中だけたどる。

    素の urlopen は転送の先をどこへでもたどるので、応答が 127.0.0.1 へ転送すると、
    手元のサービスの中身を読んでしまう（2026-10-20 の2回目のレビュー）。転送の本体は読まずに閉じる。
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        fp.close()
        if not newurl.startswith(API + "/"):
            raise ValueError(f"API の外への転送はたどらない: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)
_OPENER = urllib.request.build_opener(_SameOrigin)

def _user_agent() -> str:
    return "Cylpeng/imozuru"

def get(path: str, **params) -> dict:
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": _user_agent()})
    with _OPENER.open(req, timeout=60) as res:
        body = res.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError(f"応答が {MAX_BYTES:,} バイトを超える")
    return json.loads(body)

def clean(s: object) -> str:
    """API の値を1行の出力に入れる形にする。タブ・改行の仲間・制御文字は空白にする。

    題名や著者名は論文の著者や登録者が書く。タブや改行が残ると列や行が増え、エージェントが表を読み違える。
    端末を操る ESC の並びも、ここで消す。
    文字の向きを変える制御文字（U+202E など）と幅の無い空白も消す。題名の一部を逆向きに見せたり、
    見た目が同じで中身の違う文字列を作ったりできる。ZWJ・ZWNJ は絵文字や一部の文字で要るので残す。
    """
    return re.sub(r"[\s\x00-\x1f\x7f-\x9f\u2028\u2029\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]+", " ", str(s)).strip()

def search_title(key: str) -> list[dict]:
    """題名だけを対象に探し、被引用の多い順に5件返す。

    全文検索（search=）は解説記事や重複の記録が上に来て、Kuhlthau 1991 の本体が
    5位以内に出なかった。題名に絞って被引用順に並べると本体が1位に来た。
    題名に著者名を混ぜると外れるので、題名の語だけを渡す。

    登録された題名が副題抜きのことがある（Marchionini 2006 は "Exploratory search"
    だけ）。全部の語では0件になるため、0件なら前半の3語で引き直す。
    中国語・日本語の題名は語の間に空白が無く、1語に見えて前半の3語では引き直せない。
    そこで、空白で割って1語だけの長い非 ASCII の題名（12 字超）は、先頭 10 字で引き直す。
    全角の区切り（：、，・—–）は空白と同じに扱い、副題の前後を別の語にする。
    """
    words = re.sub(r"[,:：、，・—–]", " ", key).split()
    if not words:  # 空の条件で問い合わせると、題名を絞らない検索になる
        return []
    candidates = [words]
    # 3語以下なら前半の3語は全部と同じ。同じ問い合わせを2回送って枠を使わない
    if len(words) > 3:
        candidates.append(words[:3])
    elif len(words) == 1 and len(words[0]) > 12 and not words[0].isascii():
        candidates.append([words[0][:10]])
    for terms in candidates:
        hits = get("/works", filter="title.search:" + " ".join(terms),
                   sort="cited_by_count:desc", **{"per-page": 5}, select=FIELDS)["results"]
        if hits:
            return hits
    return []

def resolve(key: str) -> dict:
    """DOI・OpenAlex ID・題名のどれからでも論文を1本引く。題名なら被引用の最も多い1本。

    ID と DOI は API の道筋に入る。「?」や「../」を含む値で問い合わせの形を変えられないよう、
    ID は形を確かめ、DOI は「.」「..」の区切りを断ってから符号化して入れる。
    doi.org の URL は % で符号化済みなので、一度戻してから符号化する（二重にすると %28 が %2528 になる）。
    """
    if WORK_ID.fullmatch(key) or "openalex.org/" in key:
        wid = key.rstrip("/").rsplit("/", 1)[-1]
        if not WORK_ID.fullmatch(wid):
            raise SystemExit(f"OpenAlex の ID の形ではない: {clean(key)}")
        return get(f"/works/{wid}", select=FIELDS)
    if key.startswith("10.") or "doi.org/" in key:
        doi = urllib.parse.unquote(key.split("doi.org/")[-1]) if "doi.org/" in key else key
        if any(part in {".", ".."} for part in doi.split("/")):
            raise SystemExit(f"DOI に「.」か「..」の区切りがある: {clean(key)}")
        return get(f"/works/doi:{urllib.parse.quote(doi, safe='/')}", select=FIELDS)
    hits = search_title(key)
    if not hits:
        raise SystemExit(f"見つからない: {clean(key)}")
    return hits[0]

def safe_http_url(value: object) -> str | None:
    """記録に入れてよい http(s) の URL なら前後の空白を外して返し、そうでなければ None。

    API の応答は信用せず、_core.normalize_origin と同じ検査（資格情報・ポート 0・空白や引用符・
    制御文字・向きを変える字）を通す。javascript: や ftp: など http(s) 以外の書き方も除く。
    """
    if not isinstance(value, str):
        return None
    try:
        _core.normalize_origin(value)
        scheme = urllib.parse.urlsplit(value.strip()).scheme
    except ValueError:
        return None
    return value.strip() if scheme in ("http", "https") else None

def alternative_links(url: str, candidates: list[object]) -> list[str]:
    """代替リンクから、安全でないものと、url か先に出たものと同じ出典のものを除く。

    同じ出典かは _core.normalize_url_key で見る（arXiv の abs／pdf／バージョン、追跡用パラメータ、http／https の違い）。
    """
    seen = {_core.normalize_url_key(url)}
    kept = []
    for candidate in candidates:
        link = safe_http_url(candidate)
        if link is None:
            continue
        key = _core.normalize_url_key(link)
        if key not in seen:
            seen.add(key)
            kept.append(link)
    return kept

def work_hit(w: dict) -> dict | None:
    """OpenAlex の論文 1 本を、記録の hit にする。URL は DOI を先に、無ければ OpenAlex の頁。使える URL が無ければ None。"""
    url = next((u for u in map(safe_http_url, (w.get("doi"), w.get("id"))) if u), None)
    if url is None:
        return None
    location = w.get("best_oa_location")
    oa = location.get("pdf_url") if isinstance(location, dict) else None
    hit = {"title": clean(w.get("display_name") or ""), "url": url}
    also = alternative_links(url, [oa])
    if also:
        hit["also"] = also
    return hit
