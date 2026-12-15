# Adapted from imozuru, Copyright (c) 2026 MaryCache. MIT; see LICENSE and UPSTREAM.md.
from __future__ import annotations
import dataclasses
import html
import http.client
import json
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from xml.parsers import expat
from . import _core
from . import chain
from . import fetch
SCHEMA_VERSION = 1
CANDIDATES_FILE = "candidates.jsonl"
ALL_DBS: tuple[str, ...] = (
    "openalex",
    "crossref",
    "s2",
    "arxiv",
)
DB_PRIORITY: tuple[str, ...] = (
    "crossref",
    "openalex",
    "s2",
    "arxiv",
)
DEFAULT_BASE_URLS: dict[str, str] = {
    "openalex": "https://api.openalex.org",
    "crossref": "https://api.crossref.org",
    "s2": "https://api.semanticscholar.org/graph/v1",
    "arxiv": "https://export.arxiv.org",
}
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
DEFAULT_TIMEOUT = 60.0
PER_REQUEST_MAX_TIMEOUT = 20.0
MAX_API_RESPONSE_BYTES = 15_000_000
MAX_RETRY_WAIT_SECONDS = 15.0
RETRYABLE_STATUS_CODES = frozenset({429, 503, 504})
XML_MAX_ELEMENTS = 200_000
XML_MAX_DEPTH = 200
MAX_INVERTED_INDEX_POS = 100_000
MIN_TITLE_DEDUP_CHARS = 12
MAX_MAILTO_OCTETS = 254
S2_FIELDS = (
    "paperId,externalIds,title,abstract,year,venue,citationCount,"
    "isOpenAccess,openAccessPdf,authors,publicationDate"
)
_BIDI_CODEPOINTS = frozenset({
    *range(0x202A, 0x202F),
    *range(0x2066, 0x206A),
    0x061C,
    0x200E,
    0x200F,
})
_PRESERVED_FORMAT_CODEPOINTS = frozenset({0x200C, 0x200D, *range(0xFE00, 0xFE10)})
_URL_IN_TEXT = re.compile(r"https?://[^\s\"'<>)\]]+")
_ASCII_DIGITS = re.compile(r"[0-9]+")
_ARXIV_FIELD_PREFIX = re.compile(r"^(?:all|ti|au|abs|co|jr|cat|rn|id):")
_ARXIV_ID_EXTRACT = re.compile(
    r"(?:arxiv\.org/(?:abs|pdf|html)/|10\.48550/arxiv\.|^arxiv:)([0-9]{4}\.[0-9]{4,5}|[a-z-]+(?:\.[a-z-]+)?/[0-9]{7})(?:v[0-9]+)?",
    re.I,
)
OPENALEX_429_HINT = "OpenAlex rate limit; retry later."

@dataclasses.dataclass(frozen=True)
class DedupStats:
    """重複除去前後の件数内訳。PRISMA-S の件数恒等式にそのまま接続する。"""

    raw_total: int
    unique_total: int
    duplicates_removed: int
    raw_by_db: dict[str, int]
    algorithm: str = "imozuru-dedup-v1"

    def to_dict(self) -> dict[str, object]:
        return {
            "algorithm": self.algorithm,
            "raw_total": self.raw_total,
            "unique_total": self.unique_total,
            "duplicates_removed": self.duplicates_removed,
            "raw_by_db": dict(self.raw_by_db),
        }

@dataclasses.dataclass
class SearchReport:
    """1回の横断検索の統合結果と各DBの状態。"""

    query: str
    dbs: tuple[str, ...]
    searched_at: str
    candidates: list[dict[str, object]]
    dedup_stats: DedupStats
    provider_statuses: dict[str, str]
    provider_errors: list[dict[str, object]]
    skipped_dbs: list[dict[str, str]]
    per_db_hits: dict[str, list[dict[str, object]]]
    request_urls: dict[str, list[str]]
    limits: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "query": self.query,
            "dbs": list(self.dbs),
            "searched_at": self.searched_at,
            "limits": dict(self.limits),
            "dedup": self.dedup_stats.to_dict(),
            "provider_statuses": dict(self.provider_statuses),
            "provider_errors": list(self.provider_errors),
            "skipped_dbs": list(self.skipped_dbs),
            "request_urls": {k: list(v) for k, v in self.request_urls.items()},
            "candidates": list(self.candidates),
        }

def validate_search_query(query: str) -> str:
    """検索語を入口で検証する。NUL と双方向制御文字は書き換えず拒否し、ZWJ 等は保持する。"""
    if not isinstance(query, str):
        raise ValueError("検索語は文字列で指定する")
    if "\x00" in query or any(ord(ch) in _BIDI_CODEPOINTS for ch in query):
        raise ValueError("検索語に NUL または双方向制御文字は使えない")
    normalized = " ".join(query.split())
    if not normalized:
        raise ValueError("検索語が空")
    return normalized

def sanitize_metadata_text(value: object, *, multiline: bool = False) -> str:
    """外部API由来の未信頼文字列から制御文字・ESC・Bidi・不可視空白を除去し、ZWJ/ZWNJ/異体字セレクタを残す。"""
    if value is None:
        return ""
    raw = str(value)
    out: list[str] = []
    for ch in raw:
        cp = ord(ch)
        if cp in _PRESERVED_FORMAT_CODEPOINTS:
            out.append(ch)
            continue
        if ch in ("\n", "\t") and multiline:
            out.append("\n" if ch == "\n" else " ")
            continue
        if ch in ("\r", "\n", "\t") or cp in (0x2028, 0x2029):
            out.append(" ")
            continue
        if cp in _BIDI_CODEPOINTS or cp in (0x200B, 0xFEFF) or 0x2060 <= cp <= 0x2064:
            continue
        cat = unicodedata.category(ch)
        if cat in ("Cc", "Cs") or (cat == "Cf" and cp not in _PRESERVED_FORMAT_CODEPOINTS):
            continue
        out.append(ch)
    joined = "".join(out)
    if multiline:
        lines = [" ".join(line.split()) for line in joined.split("\n")]
        return "\n".join(line for line in lines if line).strip()
    return " ".join(joined.split())

def redact_free_text(text: object) -> str:
    """エラー文や記録文字列に紛れた URL クエリ秘密鍵・連絡先メールおよび環境変数の生秘密値をマスクする。"""
    cleaned = sanitize_metadata_text(text)
    cleaned = _URL_IN_TEXT.sub(lambda m: _core.redact_logged_url(m.group(0)), cleaned)
    return cleaned

def _user_agent() -> str:
    return "Cylpeng/imozuru"

def _clean_safe_url(value: object) -> str | None:
    """http(s) かつ資格情報・海賊版ホストを含まない URL だけを返す。"""
    safe = chain.safe_http_url(value)
    if safe is None:
        return None
    if _core.is_pirate_host(safe):
        return None
    return safe

def _normalize_published_date(raw_date: object, fallback_year: int | None = None) -> str | None:
    """外部APIの多様な日付文字列を fetch.check_published 互換の YYYY[-MM[-DD]] に整える。"""
    text = sanitize_metadata_text(raw_date)
    if text:
        m = re.match(r"^([0-9]{4})(?:[-/]([0-9]{1,2})(?:[-/]([0-9]{1,2}))?)?", text)
        if m:
            y, mo, da = m.group(1), m.group(2), m.group(3)
            candidates: list[str] = []
            if mo and da:
                candidates.append(f"{y}-{int(mo):02d}-{int(da):02d}")
            if mo:
                candidates.append(f"{y}-{int(mo):02d}")
            candidates.append(y)
            for cand in candidates:
                try:
                    return fetch.check_published(cand)
                except ValueError:
                    continue
    if isinstance(fallback_year, int) and 1000 <= fallback_year <= 9999:
        return str(fallback_year)
    return None

def _split_author_name(full_name: str) -> dict[str, str] | None:
    """単一文字列の著者名を family / given に分解する。"""
    cleaned = sanitize_metadata_text(full_name)
    if not cleaned:
        return None
    if "," in cleaned:
        family, _, given = cleaned.partition(",")
        return {"family": family.strip(), "given": given.strip()}
    parts = cleaned.split()
    if len(parts) == 1:
        return {"family": parts[0], "given": ""}
    # 和名（「高橋 健二」のように空白区切りで全要素が非ASCII）は先頭を姓とする。
    if all(not p.isascii() for p in parts):
        return {"family": parts[0], "given": " ".join(parts[1:])}
    return {"family": parts[-1], "given": " ".join(parts[:-1])}

@dataclasses.dataclass(frozen=True)
class _AllowedEndpoint:
    scheme: str
    host: str
    port: int
    path_prefix: str

def _parse_allowed_endpoint(db_id: str, base_url: str) -> _AllowedEndpoint:
    """DB ごとのベース URL を一度だけ正規化して許可オリジン境界を作る（SEC-10-A1）。"""
    if not isinstance(base_url, str) or any(ord(c) < 0x20 or ord(c) == 0x7F for c in base_url):
        raise ValueError(f"{db_id} のベース URL が不正")
    parts = urllib.parse.urlsplit(base_url.strip().rstrip("/"))
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"{db_id} のベース URL に http(s) ホストが無い")
    if "@" in parts.netloc or "%" in parts.netloc:
        raise ValueError(f"{db_id} のベース URL に資格情報や % は使えない")
    host = _core.ascii_host(parts.hostname).lower()
    port = parts.port or (443 if scheme == "https" else 80)
    if scheme != "https" or base_url != DEFAULT_BASE_URLS[db_id]:
        raise ValueError(f"{db_id} の本番通信は https:// のみ許可する")
    prefix = parts.path.rstrip("/")
    return _AllowedEndpoint(
        scheme=scheme,
        host=host,
        port=port,
        path_prefix=prefix,
    )

def _matches_endpoint(url: str, endpoint: _AllowedEndpoint) -> bool:
    """URL が許可された (scheme, host, port, path_prefix) の内側にあるか判定する。"""
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in url):
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port or (443 if parts.scheme.lower() == "https" else 80)
        host = _core.ascii_host(parts.hostname or "").lower()
    except ValueError:
        return False
    if "@" in parts.netloc or "%" in parts.netloc:
        return False
    if (parts.scheme.lower(), host, port) != (endpoint.scheme, endpoint.host, endpoint.port):
        return False
    if endpoint.path_prefix:
        return parts.path == endpoint.path_prefix or parts.path.startswith(endpoint.path_prefix + "/")
    return parts.path.startswith("/") and len(parts.path) >= 2

class _ExactCaseHeaderMixin:
    """urllib.request が X-Api-Key に正規化するヘッダ名を、仕様上大小区別のある x-api-key に戻して送出する。"""

    def putheader(self, header: str, *values: str) -> None:
        if isinstance(header, str) and header.lower() == "x-api-key":
            header = "x-api-key"
        super().putheader(header, *values)  # type: ignore[misc]

class _ScholarPinnedHTTPConnection(_ExactCaseHeaderMixin, fetch._PinnedHTTPConnection):
    pass

class _ScholarPinnedHTTPSConnection(_ExactCaseHeaderMixin, fetch._PinnedHTTPSConnection):
    pass

class _ScholarPinnedHTTPHandler(fetch._PinnedHTTPHandler):
    def http_open(self, req: urllib.request.Request):
        if req.has_proxy():
            return self.do_open(http.client.HTTPConnection, req)
        return self.do_open(_ScholarPinnedHTTPConnection, req)

class _ScholarPinnedHTTPSHandler(fetch._PinnedHTTPSHandler):
    def https_open(self, req: urllib.request.Request):
        kwargs: dict[str, object] = {"context": self._context}
        if hasattr(self, "_check_hostname"):
            kwargs["check_hostname"] = self._check_hostname
        return self.do_open(_ScholarPinnedHTTPSConnection, req, **kwargs)

class _HostAllowlistRedirectHandler(urllib.request.HTTPRedirectHandler):
    """許可オリジン外へのリダイレクトを遮断し、応答ボディを読まずに即座に閉じる。"""

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302

    def __init__(self, endpoint: _AllowedEndpoint) -> None:
        super().__init__()
        self._endpoint = endpoint

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        fp.close()
        if not isinstance(newurl, str) or newurl.startswith("//"):
            raise fetch.UnsafeURL(f"API の外への転送はたどらない: {_core.redact_logged_url(str(newurl))}")
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        if not _matches_endpoint(resolved, self._endpoint):
            raise fetch.UnsafeURL(f"API の外への転送はたどらない: {_core.redact_logged_url(resolved)}")
        problem = fetch.url_problem(resolved)
        if problem:
            raise fetch.UnsafeURL(f"転送先 {_core.redact_logged_url(resolved)}: {problem}")
        redirected = super().redirect_request(
            req, fp, 307 if code == 308 else code, msg, headers, _core.ascii_url(resolved)
        )
        return redirected

def _build_db_opener(endpoint: _AllowedEndpoint) -> urllib.request.OpenerDirector:
    redirect = _HostAllowlistRedirectHandler(endpoint)
    return urllib.request.build_opener(redirect, _ScholarPinnedHTTPHandler, _ScholarPinnedHTTPSHandler)

class _ScholarTransport:
    """レート間隔・全体 deadline・Retry-After 付き単発再試行を一元管理する通信層。"""

    def __init__(
        self,
        *,
        deadline: float,
        sleep_fn: Callable[[float], None],
        monotonic_fn: Callable[[], float],
    ) -> None:
        self._deadline = deadline
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._last_call_at: dict[str, float] = {}

    def _rate_interval(self, db_id: str) -> float:
        if db_id == "openalex":
            return 0.2
        if db_id == "crossref":
            return 0.5
        if db_id == "s2":
            return 1.1
        if db_id == "arxiv":
            return 3.1
        return 0.5

    def _wait_rate_slot(self, db_id: str) -> None:
        prev = self._last_call_at.get(db_id)
        if prev is not None:
            wait = self._rate_interval(db_id) - (self._monotonic() - prev)
            if wait > 0:
                if self._monotonic() + wait >= self._deadline:
                    raise TimeoutError("レート待機中に検索の制限時間を超えた")
                self._sleep(wait)

    def get_bytes(
        self,
        db_id: str,
        endpoint: _AllowedEndpoint,
        url: str,
        *,
        extra_headers: dict[str, str] | None = None,
        recorded_urls: list[str] | None = None,
    ) -> bytes:
        redacted = _core.redact_logged_url(url)
        if recorded_urls is not None:
            recorded_urls.append(redacted)
        if not _matches_endpoint(url, endpoint):
            raise fetch.UnsafeURL(f"許可された API エンドポイント外の URL: {redacted}")
        problem = fetch.url_problem(url)
        if problem:
            raise fetch.UnsafeURL(problem)
        headers = {"User-Agent": _user_agent(), "Accept": "*/*"}
        if extra_headers:
            headers.update(extra_headers)
        opener = _build_db_opener(endpoint)

        # OpenAlex 無認証時の 429 は高負荷による即時拒否のため、無駄な待機をせず呼び手へ返して案内を出す。
        no_openalex_key = db_id == "openalex"

        for attempt in range(2):
            self._wait_rate_slot(db_id)
            remaining = self._deadline - self._monotonic()
            if remaining <= 0.05:
                raise TimeoutError("検索の制限時間を超えた")
            timeout = min(PER_REQUEST_MAX_TIMEOUT, max(0.5, remaining))
            req = urllib.request.Request(_core.ascii_url(url), headers=headers)
            self._last_call_at[db_id] = self._monotonic()
            try:
                with opener.open(req, timeout=timeout) as res:
                    body = res.read(MAX_API_RESPONSE_BYTES + 1)
                    if len(body) > MAX_API_RESPONSE_BYTES:
                        raise ValueError(f"API 応答が {MAX_API_RESPONSE_BYTES:,} バイトを超える")
                    if isinstance(res.length, int) and res.length > 0:
                        raise ValueError("API 応答が途中で切断された")
                    ctype = res.headers.get("Content-Type", "")
                    if fetch._needs_gzip_decode(res.headers, ctype, body):
                        body = fetch._decompress_gzip_bounded(body, MAX_API_RESPONSE_BYTES)
                    return body
            except urllib.error.HTTPError as e:
                code = e.code
                retry_hdr = e.headers.get("Retry-After") if e.headers else None
                e.close()
                if code == 429 and no_openalex_key:
                    raise
                if code not in RETRYABLE_STATUS_CODES or attempt >= 1:
                    raise
                parsed_after = fetch._parse_retry_after(retry_hdr)
                if parsed_after is not None:
                    if parsed_after > MAX_RETRY_WAIT_SECONDS:
                        raise
                    wait = parsed_after + random.uniform(0.0, 0.25)
                else:
                    wait = min(MAX_RETRY_WAIT_SECONDS, 1.0 * random.uniform(0.5, 1.5))
                if self._monotonic() + wait >= self._deadline:
                    raise
                self._sleep(wait)
            except (TimeoutError, urllib.error.URLError) as e:
                if not fetch._is_retryable_url_error(e) or attempt >= 1:
                    raise
                wait = min(MAX_RETRY_WAIT_SECONDS, 1.0 * random.uniform(0.5, 1.5))
                if self._monotonic() + wait >= self._deadline:
                    raise
                self._sleep(wait)
        raise TimeoutError("API 再試行の上限に達した")

def parse_xml_safely(xml_bytes: bytes) -> ET.Element:
    """ENTITY 宣言・外部実体参照・要素爆弾を Expat で拒否してから ElementTree に変換する。"""
    if not xml_bytes or not xml_bytes.strip():
        raise ValueError("空の XML 応答")

    def refuse_entity(*_args: object) -> None:
        raise ValueError("XML が ENTITY を宣言している")

    count = 0
    depth = 0

    def start(_tag: str, _attrs: dict[str, str]) -> None:
        nonlocal count, depth
        count += 1
        depth += 1
        if count > XML_MAX_ELEMENTS or depth > XML_MAX_DEPTH:
            raise ValueError("XML の要素数か深さが上限を超えた")

    def end(_tag: str) -> None:
        nonlocal depth
        depth -= 1

    parser = expat.ParserCreate()
    parser.EntityDeclHandler = refuse_entity
    parser.ExternalEntityRefHandler = refuse_entity
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    try:
        parser.Parse(xml_bytes, True)
        return ET.fromstring(xml_bytes)
    except (expat.ExpatError, ET.ParseError) as e:
        raise ValueError(f"壊れた XML 応答: {redact_free_text(e)}") from e

def reconstruct_inverted_abstract(inverted_index: object) -> str:
    """OpenAlex の転置索引（語 → 位置配列）から平文抄録を安全に復元する。"""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return ""
    pairs: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        clean_word = sanitize_metadata_text(word)
        if not clean_word:
            continue
        for pos in positions:
            if type(pos) is int and 0 <= pos <= MAX_INVERTED_INDEX_POS:
                pairs.append((pos, clean_word))
    pairs.sort(key=lambda item: item[0])
    return " ".join(word for _, word in pairs)

def strip_xml_tags(raw_text: object) -> str:
    """Crossref 抄録に含まれる JATS タグや HTML 実体参照を平文へ戻す。"""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return ""
    without_jats_heading = re.sub(r"<(?:jats:)?title\b[^>]*>.*?</(?:jats:)?title>", " ", raw_text, flags=re.I | re.S)
    without_tags = re.sub(r"<[^>]+>", " ", without_jats_heading)
    return sanitize_metadata_text(html.unescape(without_tags))

def _extract_arxiv_bare_id(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    m = _ARXIV_ID_EXTRACT.search(text)
    if m:
        return m.group(1).lower()
    try:
        key = _core.normalize_origin(f"arxiv:{text}")
        if key.startswith("arxiv:"):
            return key[len("arxiv:"):]
    except ValueError:
        pass
    return None

def _search_openalex(
    transport: _ScholarTransport,
    endpoint: _AllowedEndpoint,
    base_url: str,
    query: str,
    *,
    year_from: int | None,
    year_to: int | None,
    limit: int,
    oa_only: bool,
    recorded_urls: list[str],
) -> list[dict[str, object]]:
    params: dict[str, str] = {"search": query, "per-page": str(limit)}
    filters: list[str] = []
    if year_from is not None and year_to is not None and year_from == year_to:
        filters.append(f"publication_year:{year_from}")
    else:
        if year_from is not None:
            filters.append(f"from_publication_date:{year_from}-01-01")
        if year_to is not None:
            filters.append(f"to_publication_date:{year_to}-12-31")
    if oa_only:
        filters.append("is_oa:true")
    if filters:
        params["filter"] = ",".join(filters)

    url = f"{base_url.rstrip('/')}/works?{urllib.parse.urlencode(params)}"
    raw = transport.get_bytes("openalex", endpoint, url, recorded_urls=recorded_urls)
    payload = json.loads(raw.decode("utf-8"))
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise ValueError("OpenAlex 応答の results が配列ではない")

    out: list[dict[str, object]] = []
    for item in results[:limit]:
        if not isinstance(item, dict):
            continue
        doi = fetch.normalize_doi(str(item.get("doi") or "")) or None
        raw_id = sanitize_metadata_text(item.get("id"))
        wid = raw_id.rstrip("/").rsplit("/", 1)[-1] if raw_id else ""
        openalex_id = wid if re.fullmatch(r"W[0-9]+", wid) else None

        ids_obj = item.get("ids") if isinstance(item.get("ids"), dict) else {}
        pmid_raw = str(ids_obj.get("pmid") or "")
        pmid_match = re.search(r"([0-9]{1,12})/?$", pmid_raw)
        pmid = pmid_match.group(1) if pmid_match else None
        pmcid_raw = str(ids_obj.get("pmcid") or "")
        pmcid_match = re.search(r"(PMC[0-9]+)", pmcid_raw, re.I)
        pmcid = pmcid_match.group(1).upper() if pmcid_match else None
        arxiv_id = _extract_arxiv_bare_id(doi or "") or _extract_arxiv_bare_id(raw_id)

        title = sanitize_metadata_text(item.get("display_name") or item.get("title"))
        authors: list[dict[str, str]] = []
        for ship in item.get("authorships") or []:
            if not isinstance(ship, dict):
                continue
            author_obj = ship.get("author") if isinstance(ship.get("author"), dict) else {}
            parsed = _split_author_name(str(author_obj.get("display_name") or ""))
            if parsed:
                authors.append(parsed)

        pub_year = item.get("publication_year")
        year = pub_year if type(pub_year) is int and 1000 <= pub_year <= 9999 else None
        if year is not None and ((year_from is not None and year < year_from) or (year_to is not None and year > year_to)):
            continue
        published = _normalize_published_date(item.get("publication_date"), year)

        prim_loc = item.get("primary_location") if isinstance(item.get("primary_location"), dict) else {}
        source_obj = prim_loc.get("source") if isinstance(prim_loc.get("source"), dict) else {}
        venue = sanitize_metadata_text(source_obj.get("display_name")) or None
        host_org = sanitize_metadata_text(source_obj.get("host_organization_name"))

        biblio = item.get("biblio") if isinstance(item.get("biblio"), dict) else {}
        volume = sanitize_metadata_text(biblio.get("volume")) or None
        issue = sanitize_metadata_text(biblio.get("issue")) or None
        fp = sanitize_metadata_text(biblio.get("first_page"))
        lp = sanitize_metadata_text(biblio.get("last_page"))
        pages = f"{fp}-{lp}" if fp and lp and fp != lp else (fp or lp or None)

        oa_block = item.get("open_access") if isinstance(item.get("open_access"), dict) else {}
        best_oa = item.get("best_oa_location") if isinstance(item.get("best_oa_location"), dict) else {}
        is_oa = bool(oa_block.get("is_oa") or best_oa.get("is_oa") or best_oa.get("pdf_url"))

        oa_urls: list[str] = []
        for cand in (
            best_oa.get("pdf_url"),
            oa_block.get("oa_url"),
            best_oa.get("landing_page_url") if is_oa else None,
        ):
            safe_u = _clean_safe_url(cand)
            if safe_u and safe_u not in oa_urls:
                oa_urls.append(safe_u)
        for loc in item.get("locations") or []:
            if isinstance(loc, dict) and loc.get("is_oa"):
                for cand in (loc.get("pdf_url"), loc.get("landing_page_url")):
                    safe_u = _clean_safe_url(cand)
                    if safe_u and safe_u not in oa_urls:
                        oa_urls.append(safe_u)

        landing = (
            (f"https://doi.org/{doi}" if doi else None)
            or _clean_safe_url(prim_loc.get("landing_page_url"))
            or _clean_safe_url(raw_id)
            or (oa_urls[0] if oa_urls else None)
        )
        if not landing:
            continue

        cited = item.get("cited_by_count")
        cited_count = cited if type(cited) is int and cited >= 0 else None
        abstract = reconstruct_inverted_abstract(item.get("abstract_inverted_index"))

        out.append({
            "db": "openalex",
            "doi": doi,
            "external_ids": {
                "pmid": pmid,
                "pmcid": pmcid,
                "arxiv": arxiv_id,
                "openalex": openalex_id,
                "crid": None,
            },
            "title": title,
            "authors": authors,
            "year": year,
            "published": published,
            "venue": venue,
            "volume": volume,
            "issue": issue,
            "pages": pages,
            "host_org": host_org,
            "cited_by_count": cited_count,
            "abstract": abstract,
            "is_oa": is_oa,
            "primary_url": landing,
            "oa_urls": oa_urls,
            "tdm_links": [],
        })
    return out

def _crossref_date(item: dict[str, object]) -> tuple[int | None, str | None]:
    for key in ("published-print", "published-online", "published", "issued"):
        block = item.get(key)
        if not isinstance(block, dict):
            continue
        parts_outer = block.get("date-parts")
        if not isinstance(parts_outer, list) or not parts_outer or not isinstance(parts_outer[0], list):
            continue
        nums = [p for p in parts_outer[0] if type(p) is int]
        if not nums or not (1000 <= nums[0] <= 9999):
            continue
        year = nums[0]
        raw = "-".join(f"{n:02d}" if idx > 0 else str(n) for idx, n in enumerate(nums[:3]))
        return year, _normalize_published_date(raw, year)
    return None, None

def _search_crossref(
    transport: _ScholarTransport,
    endpoint: _AllowedEndpoint,
    base_url: str,
    query: str,
    *,
    year_from: int | None,
    year_to: int | None,
    limit: int,
    recorded_urls: list[str],
) -> list[dict[str, object]]:
    params: dict[str, str] = {"query": query, "rows": str(limit)}
    filters: list[str] = []
    if year_from is not None:
        filters.append(f"from-pub-date:{year_from}")
    if year_to is not None:
        filters.append(f"until-pub-date:{year_to}")
    if filters:
        params["filter"] = ",".join(filters)

    url = f"{base_url.rstrip('/')}/works?{urllib.parse.urlencode(params)}"
    raw = transport.get_bytes("crossref", endpoint, url, recorded_urls=recorded_urls)
    payload = json.loads(raw.decode("utf-8"))
    msg = payload.get("message") if isinstance(payload, dict) else None
    items = msg.get("items") if isinstance(msg, dict) else None
    if not isinstance(items, list):
        raise ValueError("Crossref 応答の message.items が配列ではない")

    out: list[dict[str, object]] = []
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        doi = fetch.normalize_doi(str(item.get("DOI") or "")) or None
        titles = item.get("title") if isinstance(item.get("title"), list) else []
        raw_title = next((t for t in titles if isinstance(t, str) and t.strip()), "")
        title = sanitize_metadata_text(html.unescape(raw_title))

        containers = item.get("container-title") if isinstance(item.get("container-title"), list) else []
        raw_venue = next((c for c in containers if isinstance(c, str) and c.strip()), "")
        venue = sanitize_metadata_text(html.unescape(raw_venue)) or None

        authors: list[dict[str, str]] = []
        for au in item.get("author") or []:
            if not isinstance(au, dict):
                continue
            fam = sanitize_metadata_text(html.unescape(str(au.get("family") or au.get("name") or "")))
            giv = sanitize_metadata_text(html.unescape(str(au.get("given") or "")))
            if fam:
                authors.append({"family": fam, "given": giv})

        year, published = _crossref_date(item)
        if year is not None and ((year_from is not None and year < year_from) or (year_to is not None and year > year_to)):
            continue

        volume = sanitize_metadata_text(item.get("volume")) or None
        issue = sanitize_metadata_text(item.get("issue")) or None
        pages = sanitize_metadata_text(item.get("page")) or None
        cited = item.get("is-referenced-by-count")
        cited_count = cited if type(cited) is int and cited >= 0 else None
        abstract = strip_xml_tags(item.get("abstract"))

        tdm_links: list[dict[str, str]] = []
        for lnk in item.get("link") or []:
            if not isinstance(lnk, dict):
                continue
            if str(lnk.get("intended-application") or "").lower() == "text-mining":
                safe_u = _clean_safe_url(lnk.get("URL"))
                if safe_u:
                    ctype = sanitize_metadata_text(lnk.get("content-type")) or "application/octet-stream"
                    tdm_links.append({"url": safe_u, "content_type": ctype})

        is_oa = False
        oa_urls: list[str] = []
        for lic in item.get("license") or []:
            if isinstance(lic, dict) and "creativecommons.org" in str(lic.get("URL") or "").lower():
                is_oa = True
        resource = item.get("resource") if isinstance(item.get("resource"), dict) else {}
        prim_res = resource.get("primary") if isinstance(resource.get("primary"), dict) else {}
        res_url = _clean_safe_url(prim_res.get("URL"))
        if is_oa and res_url:
            oa_urls.append(res_url)

        landing = (f"https://doi.org/{doi}" if doi else None) or _clean_safe_url(item.get("URL")) or res_url
        if not landing:
            continue

        out.append({
            "db": "crossref",
            "publication_type": sanitize_metadata_text(item.get("type")),
            "doi": doi,
            "external_ids": {
                "pmid": None,
                "pmcid": None,
                "arxiv": _extract_arxiv_bare_id(doi or ""),
                "openalex": None,
                "crid": None,
            },
            "title": title,
            "authors": authors,
            "year": year,
            "published": published,
            "venue": venue,
            "volume": volume,
            "issue": issue,
            "pages": pages,
            "host_org": sanitize_metadata_text(item.get("publisher")),
            "cited_by_count": cited_count,
            "abstract": abstract,
            "is_oa": is_oa,
            "primary_url": landing,
            "oa_urls": oa_urls,
            "tdm_links": tdm_links,
        })
    return out

def _search_s2(
    transport: _ScholarTransport,
    endpoint: _AllowedEndpoint,
    base_url: str,
    query: str,
    *,
    year_from: int | None,
    year_to: int | None,
    limit: int,
    oa_only: bool,
    recorded_urls: list[str],
) -> list[dict[str, object]]:
    params: dict[str, str] = {
        "query": query,
        "limit": str(min(limit, MAX_LIMIT)),
        "fields": S2_FIELDS,
    }
    if year_from is not None or year_to is not None:
        if year_from is not None and year_to is not None and year_from == year_to:
            params["year"] = str(year_from)
        else:
            params["year"] = f"{year_from or ''}-{year_to or ''}"
    if oa_only:
        params["openAccessPdf"] = ""

    extra_headers: dict[str, str] = {}

    url = f"{base_url.rstrip('/')}/paper/search?{urllib.parse.urlencode(params)}"
    raw = transport.get_bytes("s2", endpoint, url, extra_headers=extra_headers, recorded_urls=recorded_urls)
    payload = json.loads(raw.decode("utf-8"))
    items = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise ValueError("Semantic Scholar 応答の data が配列ではない")

    out: list[dict[str, object]] = []
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        ext = item.get("externalIds") if isinstance(item.get("externalIds"), dict) else {}
        doi = fetch.normalize_doi(str(ext.get("DOI") or "")) or None
        pmid_raw = sanitize_metadata_text(ext.get("PubMed"))
        pmid = pmid_raw if _ASCII_DIGITS.fullmatch(pmid_raw) else None
        pmc_raw = sanitize_metadata_text(ext.get("PubMedCentral"))
        pmc_digits = re.sub(r"^pmc", "", pmc_raw, flags=re.I)
        pmcid = f"PMC{pmc_digits}" if pmc_digits and _ASCII_DIGITS.fullmatch(pmc_digits) else None
        arxiv_id = _extract_arxiv_bare_id(str(ext.get("ArXiv") or "")) or _extract_arxiv_bare_id(doi or "")
        if not doi and arxiv_id:
            # Semantic Scholar が ArXiv ID のみを返す場合も OpenAlex / Crossref の arXiv DOI と同じキーで束ねる。
            pass

        paper_id = sanitize_metadata_text(item.get("paperId"))
        title = sanitize_metadata_text(item.get("title"))
        abstract = sanitize_metadata_text(item.get("abstract"))
        raw_year = item.get("year")
        year = raw_year if type(raw_year) is int and 1000 <= raw_year <= 9999 else None
        if year is not None and ((year_from is not None and year < year_from) or (year_to is not None and year > year_to)):
            continue
        published = _normalize_published_date(item.get("publicationDate"), year)
        venue = sanitize_metadata_text(item.get("venue")) or None
        cited = item.get("citationCount")
        cited_count = cited if type(cited) is int and cited >= 0 else None

        authors: list[dict[str, str]] = []
        for au in item.get("authors") or []:
            if isinstance(au, dict):
                parsed = _split_author_name(str(au.get("name") or ""))
                if parsed:
                    authors.append(parsed)

        oa_pdf = item.get("openAccessPdf") if isinstance(item.get("openAccessPdf"), dict) else {}
        oa_url = _clean_safe_url(oa_pdf.get("url"))
        oa_urls = [oa_url] if oa_url else []
        is_oa = bool(item.get("isOpenAccess") or oa_urls)

        landing = (
            (f"https://doi.org/{doi}" if doi else None)
            or (f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else None)
            or (f"https://www.semanticscholar.org/paper/{paper_id}" if re.fullmatch(r"[A-Za-z0-9]+", paper_id) else None)
            or (oa_urls[0] if oa_urls else None)
        )
        if not landing:
            continue

        out.append({
            "db": "s2",
            "doi": doi,
            "external_ids": {
                "pmid": pmid,
                "pmcid": pmcid,
                "arxiv": arxiv_id,
                "openalex": None,
                "crid": None,
            },
            "title": title,
            "authors": authors,
            "year": year,
            "published": published,
            "venue": venue,
            "volume": None,
            "issue": None,
            "pages": None,
            "host_org": "",
            "cited_by_count": cited_count,
            "abstract": abstract,
            "is_oa": is_oa,
            "primary_url": landing,
            "oa_urls": oa_urls,
            "tdm_links": [],
        })
    return out

def _search_arxiv(
    transport: _ScholarTransport,
    endpoint: _AllowedEndpoint,
    base_url: str,
    query: str,
    *,
    year_from: int | None,
    year_to: int | None,
    limit: int,
    recorded_urls: list[str],
) -> list[dict[str, object]]:
    search_expr = query if _ARXIV_FIELD_PREFIX.match(query) else f"all:{query}"
    params = {"search_query": search_expr, "start": "0", "max_results": str(limit)}
    url = f"{base_url.rstrip('/')}/api/query?{urllib.parse.urlencode(params)}"
    raw_xml = transport.get_bytes("arxiv", endpoint, url, recorded_urls=recorded_urls)
    root = parse_xml_safely(raw_xml)

    atom_ns = "{http://www.w3.org/2005/Atom}"
    arxiv_ns = "{http://arxiv.org/schemas/atom}"
    if root.tag != f"{atom_ns}feed":
        raise ValueError("expected an arXiv Atom feed")
    out: list[dict[str, object]] = []
    for entry in root.findall(f"{atom_ns}entry"):
        raw_id = sanitize_metadata_text(entry.findtext(f"{atom_ns}id"))
        arxiv_id = _extract_arxiv_bare_id(raw_id)
        title = sanitize_metadata_text(entry.findtext(f"{atom_ns}title"))
        if title.lower() == "error" and not arxiv_id:
            raise ValueError("arXiv returned an error entry")
        abstract = sanitize_metadata_text(entry.findtext(f"{atom_ns}summary"))
        pub_raw = sanitize_metadata_text(entry.findtext(f"{atom_ns}published"))
        year = int(pub_raw[:4]) if len(pub_raw) >= 4 and _ASCII_DIGITS.fullmatch(pub_raw[:4]) else None
        if year is not None and ((year_from is not None and year < year_from) or (year_to is not None and year > year_to)):
            continue
        published = _normalize_published_date(pub_raw[:10], year)

        authors: list[dict[str, str]] = []
        for au in entry.findall(f"{atom_ns}author"):
            parsed = _split_author_name(au.findtext(f"{atom_ns}name") or "")
            if parsed:
                authors.append(parsed)

        doi = fetch.normalize_doi(sanitize_metadata_text(entry.findtext(f"{arxiv_ns}doi"))) or None
        venue = sanitize_metadata_text(entry.findtext(f"{arxiv_ns}journal_ref")) or "arXiv"

        oa_urls: list[str] = []
        for lnk in entry.findall(f"{atom_ns}link"):
            href = sanitize_metadata_text(lnk.get("href"))
            if href.startswith("http://arxiv.org/"):
                href = "https://" + href[len("http://"):]
            if (lnk.get("title") or "").lower() == "pdf" or "/pdf/" in href:
                safe_u = _clean_safe_url(href)
                if safe_u and safe_u not in oa_urls:
                    oa_urls.append(safe_u)
        if arxiv_id and not oa_urls:
            oa_urls.append(f"https://arxiv.org/pdf/{arxiv_id}.pdf")

        abs_url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else _clean_safe_url(raw_id)
        landing = (f"https://doi.org/{doi}" if doi else None) or abs_url
        if not landing:
            continue
        if abs_url and abs_url != landing and abs_url not in oa_urls:
            oa_urls.insert(0, abs_url)

        out.append({
            "db": "arxiv",
            "version_url": raw_id.replace("http://arxiv.org/", "https://arxiv.org/"),
            "doi": doi,
            "external_ids": {
                "pmid": None,
                "pmcid": None,
                "arxiv": arxiv_id,
                "openalex": None,
                "crid": None,
            },
            "title": title,
            "authors": authors,
            "year": year,
            "published": published,
            "venue": venue,
            "volume": None,
            "issue": None,
            "pages": None,
            "host_org": "arXiv",
            "cited_by_count": None,
            "abstract": abstract,
            "is_oa": True,
            "primary_url": landing,
            "oa_urls": oa_urls,
            "tdm_links": [],
        })
    return out

def _norm_title_for_dedup(title: str) -> str:
    nfkc = unicodedata.normalize("NFKC", title)
    return "".join(ch for ch in nfkc if _core._substantive(ch)).casefold()

def _norm_author_family(authors: object) -> str:
    if not isinstance(authors, list) or not authors:
        return ""
    first = authors[0]
    if not isinstance(first, dict):
        return ""
    fam = unicodedata.normalize("NFKC", str(first.get("family") or ""))
    return "".join(ch for ch in fam if _core._substantive(ch)).casefold()

def _primary_dedup_key(rec: dict[str, object]) -> str | None:
    """第1キー: 正規化 DOI または arXiv ID（10.48550/arXiv.* と arXiv URL は同一の arxiv:<id> に統合される）。"""
    doi = rec.get("doi")
    if isinstance(doi, str) and doi.strip():
        try:
            return _core.doi_key(doi)
        except ValueError:
            pass
    ext = rec.get("external_ids") if isinstance(rec.get("external_ids"), dict) else {}
    arxiv_val = ext.get("arxiv")
    if isinstance(arxiv_val, str) and arxiv_val.strip():
        try:
            return _core.normalize_origin(f"arxiv:{arxiv_val}")
        except ValueError:
            pass
    prim_url = rec.get("primary_url")
    if isinstance(prim_url, str) and prim_url.strip():
        try:
            origin_key = _core.normalize_origin(prim_url)
            if origin_key.startswith(("doi:", "arxiv:")):
                return origin_key
        except ValueError:
            pass
    return None

def _secondary_ext_keys(rec: dict[str, object]) -> list[str]:
    """第2キー: pmid / pmcid / crid の固有外部識別子。"""
    ext = rec.get("external_ids") if isinstance(rec.get("external_ids"), dict) else {}
    keys: list[str] = []
    for k in ("pmid", "pmcid", "crid"):
        val = ext.get(k)
        if isinstance(val, str) and val.strip():
            keys.append(f"{k}:{val.strip().lower()}")
    return keys

def _tertiary_title_key(rec: dict[str, object]) -> str | None:
    """第3キー: 実質12文字以上の正規化題名＋筆頭著者姓＋発行年。短題の誤統合を防止する。"""
    norm_title = _norm_title_for_dedup(str(rec.get("title") or ""))
    if len(norm_title) < MIN_TITLE_DEDUP_CHARS:
        return None
    fam = _norm_author_family(rec.get("authors"))
    year = rec.get("year")
    if not fam or type(year) is not int:
        return None
    return f"tay:{norm_title}|{fam}|{year}"

def build_expected_source_name(
    authors: list[dict[str, str]],
    year: int | None,
    title: str,
    work_key: str,
) -> str:
    """<筆頭著者姓小文字>-<年>-<題名先頭3語> から fetch.valid_source_name 適合の保存名を作る。"""
    raw_family = str(authors[0].get("family") or "") if authors else ""
    fam_tokens = [w for w in re.split(r"[^\w]+", raw_family.lower()) if w and any(_core._substantive(c) for c in w)]
    author_slug = "".join(ch for ch in (fam_tokens[0] if fam_tokens else "anon") if _core._substantive(ch))[:20] or "anon"
    year_slug = str(year) if type(year) is int and 1000 <= year <= 9999 else "nd"

    cleaned_title = unicodedata.normalize("NFC", title.lower())
    # ハイフン複合語（decision-making 等）や区切りで語を分け、先頭3語を採る。
    words = [
        "".join(ch for ch in tok if _core._substantive(ch))
        for tok in re.split(r"[\s\-_/:;,.、。・（）()\[\]\"'<>!?]+", cleaned_title)
    ]
    words = [w for w in words if w]
    if not words:
        import hashlib
        digest8 = hashlib.sha256(work_key.encode("utf-8")).hexdigest()[:8]
        title_slug = f"work-{digest8}"
    elif len(words) == 1 and not words[0].isascii() and len(words[0]) > 16:
        title_slug = words[0][:16]
    else:
        title_slug = "-".join(words[:3])[:36].strip("-")

    candidate = f"{author_slug}-{year_slug}-{title_slug}".strip(" .-")[:64].rstrip(" .-")
    if candidate.lower().endswith(".pages"):
        candidate = candidate[:-6].rstrip(" .-")
    if not candidate or not fetch.valid_source_name(candidate):
        import hashlib
        digest8 = hashlib.sha256(work_key.encode("utf-8")).hexdigest()[:8]
        candidate = f"paper-{year_slug}-{digest8}"
    return candidate

def _disambiguate_source_name(base_name: str, used_names: dict[str, str], work_key: str) -> str:
    """異なる work_key 同士が同じ expected_source_name に衝突したときだけ決定論的に連番を振る。"""
    owner = used_names.get(base_name)
    if owner is None or owner == work_key:
        used_names[base_name] = work_key
        return base_name
    seq = 2
    while True:
        trimmed = base_name[: max(1, 60 - len(str(seq)))]
        cand = f"{trimmed}-{seq}"
        if fetch.valid_source_name(cand) and used_names.get(cand) in (None, work_key):
            used_names[cand] = work_key
            return cand
        seq += 1

def _compute_work_key(
    p_key: str | None,
    ext_ids: dict[str, str | None],
    t_key: str | None,
    primary_url: str,
) -> str:
    if p_key:
        return p_key
    for k in ("pmid", "pmcid", "crid", "openalex"):
        val = ext_ids.get(k)
        if val:
            return f"{k}:{val.lower() if k == 'pmcid' else val}"
    import hashlib
    basis = t_key or _core.normalize_url_key(primary_url) or primary_url
    return f"work:{hashlib.sha256(basis.encode('utf-8')).hexdigest()[:16]}"

def _publisher_from_host_org(host_org: str) -> str | None:
    low = host_org.lower()
    for token, label in (
        ("springer", "springer_nature"),
        ("nature portfolio", "springer_nature"),
        ("elsevier", "elsevier"),
        ("wiley", "wiley"),
        ("oxford university press", "oup"),
        ("jstor", "jstor"),
        ("american association for the advancement of science", "aaas"),
        ("j-stage", "jstage"),
        ("arxiv", "arxiv"),
    ):
        if token in low:
            return label
    return None

def deduplicate_records(
    records: list[dict[str, object]],
    *,
    now: str | None = None,
    round_num: int | None = None,
    query: str = "",
) -> tuple[list[dict[str, object]], DedupStats]:
    """生レコード群を DB 優先順・3段階キーで決定論的にクラスタ統合し、統一書誌レコードと統計を返す。"""
    timestamp = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    raw_by_db: dict[str, int] = {}
    for rec in records:
        db_name = str(rec.get("db") or "unknown")
        raw_by_db[db_name] = raw_by_db.get(db_name, 0) + 1

    priority_rank = {name: idx for idx, name in enumerate(DB_PRIORITY)}
    indexed = list(enumerate(records))
    indexed.sort(key=lambda pair: (priority_rank.get(str(pair[1].get("db") or ""), 99), pair[0]))

    clusters: list[list[dict[str, object]]] = []
    cluster_pkeys: list[str | None] = []
    by_pkey: dict[str, int] = {}
    by_skey: dict[str, int] = {}
    by_tkey: dict[str, int] = {}
    by_ukey: dict[str, int] = {}

    for _, raw_rec in indexed:
        rec = dict(raw_rec)
        pkey = _primary_dedup_key(rec)
        skeys = _secondary_ext_keys(rec)
        tkey = _tertiary_title_key(rec)
        prim_url = str(rec.get("primary_url") or "")
        ukey = _core.normalize_url_key(prim_url) if prim_url else ""

        target_idx: int | None = None
        if pkey and pkey in by_pkey:
            target_idx = by_pkey[pkey]
        if target_idx is None:
            for sk in skeys:
                cand_idx = by_skey.get(sk)
                if cand_idx is not None:
                    existing_pk = cluster_pkeys[cand_idx]
                    # 異なる正規化 DOI を持つ2論文（本編と訂正記事など）は外部 ID や題名が近くても統合しない。
                    if pkey is None or existing_pk is None or existing_pk == pkey:
                        target_idx = cand_idx
                        break
        if target_idx is None and tkey and tkey in by_tkey:
            cand_idx = by_tkey[tkey]
            existing_pk = cluster_pkeys[cand_idx]
            if pkey is None or existing_pk is None or existing_pk == pkey:
                target_idx = cand_idx
        if target_idx is None and not pkey and not skeys and not tkey and ukey and ukey in by_ukey:
            target_idx = by_ukey[ukey]

        if target_idx is None:
            target_idx = len(clusters)
            clusters.append([rec])
            cluster_pkeys.append(pkey)
        else:
            clusters[target_idx].append(rec)
            if cluster_pkeys[target_idx] is None and pkey is not None:
                cluster_pkeys[target_idx] = pkey

        if pkey:
            by_pkey.setdefault(pkey, target_idx)
        for sk in skeys:
            by_skey.setdefault(sk, target_idx)
        if tkey:
            by_tkey.setdefault(tkey, target_idx)
        if ukey:
            by_ukey.setdefault(ukey, target_idx)

    unified: list[dict[str, object]] = []
    used_names: dict[str, str] = {}

    for idx, group in enumerate(clusters):
        pkey = cluster_pkeys[idx]
        doi: str | None = None
        ext_ids: dict[str, str | None] = {
            "pmid": None,
            "pmcid": None,
            "arxiv": None,
            "openalex": None,
            "crid": None,
        }
        title = ""
        authors: list[dict[str, str]] = []
        year: int | None = None
        published: str | None = None
        venue: str | None = None
        volume: str | None = None
        issue: str | None = None
        pages: str | None = None
        host_org = ""
        abstract = ""
        is_oa = False
        cited_by: dict[str, int] = {}
        oa_candidates: list[str] = []
        tdm_links: list[dict[str, str]] = []
        seen_tdm_urls: set[str] = set()
        found_in_dbs: list[str] = []
        fallback_urls: list[str] = []

        for member in group:
            db_name = str(member.get("db") or "")
            if db_name and db_name not in found_in_dbs:
                found_in_dbs.append(db_name)
            m_doi = member.get("doi")
            if not doi and isinstance(m_doi, str) and m_doi:
                doi = m_doi
            m_ext = member.get("external_ids") if isinstance(member.get("external_ids"), dict) else {}
            for ek in ext_ids:
                val = m_ext.get(ek)
                if not ext_ids[ek] and isinstance(val, str) and val.strip():
                    ext_ids[ek] = val.strip()
            if pkey and pkey.startswith("arxiv:") and not ext_ids["arxiv"]:
                ext_ids["arxiv"] = pkey[len("arxiv:"):]

            m_title = sanitize_metadata_text(member.get("title"))
            if len(m_title) > len(title):
                title = m_title
            m_authors = member.get("authors")
            if isinstance(m_authors, list) and len(m_authors) > len(authors):
                authors = [
                    {"family": sanitize_metadata_text(a.get("family")), "given": sanitize_metadata_text(a.get("given"))}
                    for a in m_authors
                    if isinstance(a, dict) and sanitize_metadata_text(a.get("family"))
                ]
            m_year = member.get("year")
            if year is None and type(m_year) is int:
                year = m_year
            m_pub = member.get("published")
            if isinstance(m_pub, str) and m_pub and (published is None or len(m_pub) > len(published)):
                published = m_pub
            for attr_name, cur_val in (("venue", venue), ("volume", volume), ("issue", issue), ("pages", pages)):
                m_val = sanitize_metadata_text(member.get(attr_name))
                if not cur_val and m_val:
                    if attr_name == "venue":
                        venue = m_val
                    elif attr_name == "volume":
                        volume = m_val
                    elif attr_name == "issue":
                        issue = m_val
                    elif attr_name == "pages":
                        pages = m_val
            if not host_org and isinstance(member.get("host_org"), str) and member["host_org"]:
                host_org = str(member["host_org"])

            m_abs = sanitize_metadata_text(member.get("abstract"))
            if len(m_abs) > len(abstract):
                abstract = m_abs
            if member.get("is_oa") is True:
                is_oa = True
            m_cited = member.get("cited_by_count")
            if db_name and type(m_cited) is int and m_cited >= 0:
                cited_by[db_name] = max(m_cited, cited_by.get(db_name, 0))

            m_prim = _clean_safe_url(member.get("primary_url"))
            if m_prim and m_prim not in fallback_urls:
                fallback_urls.append(m_prim)
            for u in member.get("oa_urls") if isinstance(member.get("oa_urls"), list) else []:
                safe_u = _clean_safe_url(u)
                if safe_u and safe_u not in oa_candidates:
                    oa_candidates.append(safe_u)
            for tdm in member.get("tdm_links") if isinstance(member.get("tdm_links"), list) else []:
                if isinstance(tdm, dict):
                    tu = _clean_safe_url(tdm.get("url"))
                    if tu and tu not in seen_tdm_urls:
                        seen_tdm_urls.add(tu)
                        tdm_links.append({
                            "url": tu,
                            "content_type": sanitize_metadata_text(tdm.get("content_type")) or "application/octet-stream",
                        })

        primary_url = (
            (f"https://doi.org/{doi}" if doi else None)
            or (f"https://arxiv.org/abs/{ext_ids['arxiv']}" if ext_ids["arxiv"] else None)
            or (fallback_urls[0] if fallback_urls else "")
        )
        primary_url = _core.redact_logged_url(primary_url)
        oa_urls = [
            _core.redact_logged_url(u)
            for u in chain.alternative_links(primary_url, oa_candidates)
            if not _core.is_pirate_host(u)
        ]
        if oa_urls:
            is_oa = True

        tkey = _tertiary_title_key({"title": title, "authors": authors, "year": year})
        work_key = _compute_work_key(pkey, ext_ids, tkey, primary_url)

        pub_hint = _core.publisher_hint(doi, primary_url)
        if pub_hint is None:
            for alt_u in (*fallback_urls, *oa_urls):
                pub_hint = _core.publisher_hint(doi, alt_u)
                if pub_hint is not None:
                    break
        if pub_hint is None:
            pub_hint = _publisher_from_host_org(host_org)
        if pub_hint is None:
            if ext_ids["arxiv"] or "arxiv" in found_in_dbs:
                pub_hint = "arxiv"

        cited_rep = 0
        for pref_db in ("openalex", "s2", "crossref"):
            if pref_db in cited_by:
                cited_rep = cited_by[pref_db]
                break
        if not cited_rep and cited_by:
            cited_rep = max(cited_by.values())

        base_source_name = build_expected_source_name(authors, year, title, work_key)
        expected_source_name = _disambiguate_source_name(base_source_name, used_names, work_key)

        unified.append({
            "schema_version": SCHEMA_VERSION,
            "work_key": work_key,
            "publication_type": next((r["publication_type"] for r in group if r.get("publication_type")), None),
            "version_urls": sorted({str(r["version_url"]) for r in group if r.get("version_url")}),
            "doi": doi,
            "external_ids": ext_ids,
            "title": title,
            "authors": authors,
            "year": year,
            "published": published,
            "venue": venue,
            "volume": volume,
            "issue": issue,
            "pages": pages,
            "publisher_hint": pub_hint,
            "cited_by_count": cited_rep,
            "cited_by": cited_by,
            "abstract": abstract,
            "is_oa": is_oa,
            "primary_url": primary_url,
            "oa_urls": oa_urls,
            "tdm_links": [
                {"url": _core.redact_logged_url(item["url"]), "content_type": item["content_type"]}
                for item in tdm_links
            ],
            "found_in_dbs": found_in_dbs,
            "expected_source_name": expected_source_name,
            "first_seen_at": sanitize_metadata_text(timestamp),
            "round": round_num if round_num is not None else 1,
            "query": sanitize_metadata_text(query),
        })

    stats = DedupStats(
        raw_total=len(records),
        unique_total=len(unified),
        duplicates_removed=len(records) - len(unified),
        raw_by_db=raw_by_db,
    )
    return unified, stats

def search_databases(
    query: str,
    *,
    dbs: tuple[str, ...] | list[str] = ALL_DBS,
    year_from: int | None = None,
    year_to: int | None = None,
    limit: int = DEFAULT_LIMIT,
    oa_only: bool = False,
    timeout: float = DEFAULT_TIMEOUT,
    now: str | None = None,
    round_num: int | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> SearchReport:
    """指定された学術DB群を横断検索し、部分障害を縮退記録したうえで重複除去済みの結果を返す。"""
    clean_query = validate_search_query(query)
    selected_dbs = tuple(dict.fromkeys(dbs))
    if not selected_dbs:
        raise ValueError("検索対象の DB を1つ以上指定する")
    unknown = [d for d in selected_dbs if d not in ALL_DBS]
    if unknown:
        raise ValueError(f"未知の DB 指定: {','.join(unknown)}")
    if not (1 <= limit <= MAX_LIMIT):
        raise ValueError(f"--limit は 1〜{MAX_LIMIT} の整数で指定する")
    if year_from is not None and not (1000 <= year_from <= 9999):
        raise ValueError("--year-from は4桁の西暦で指定する")
    if year_to is not None and not (1000 <= year_to <= 9999):
        raise ValueError("--year-to は4桁の西暦で指定する")
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ValueError("--year-from が --year-to より大きい")
    if timeout <= 0:
        raise ValueError("--timeout は正の秒数で指定する")

    searched_at = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    effective_bases = DEFAULT_BASE_URLS
    endpoints = {db_id: _parse_allowed_endpoint(db_id, effective_bases[db_id]) for db_id in selected_dbs}

    transport = _ScholarTransport(
        deadline=monotonic_fn() + timeout,
        sleep_fn=time.sleep if sleep_fn is None else sleep_fn,
        monotonic_fn=monotonic_fn,
    )

    all_raw: list[dict[str, object]] = []
    per_db_hits: dict[str, list[dict[str, object]]] = {}
    provider_statuses: dict[str, str] = {}
    provider_errors: list[dict[str, object]] = []
    skipped_dbs: list[dict[str, str]] = []
    request_urls: dict[str, list[str]] = {}

    for db_id in selected_dbs:
        request_urls[db_id] = []
        per_db_hits[db_id] = []

        base_url = effective_bases[db_id]
        endpoint = endpoints[db_id]
        try:
            if db_id == "openalex":
                db_records = _search_openalex(
                    transport, endpoint, base_url, clean_query,
                    year_from=year_from, year_to=year_to, limit=limit, oa_only=oa_only,
                    recorded_urls=request_urls[db_id],
                )
            elif db_id == "crossref":
                db_records = _search_crossref(
                    transport, endpoint, base_url, clean_query,
                    year_from=year_from, year_to=year_to, limit=limit,
                    recorded_urls=request_urls[db_id],
                )
            elif db_id == "s2":
                db_records = _search_s2(
                    transport, endpoint, base_url, clean_query,
                    year_from=year_from, year_to=year_to, limit=limit, oa_only=oa_only,
                    recorded_urls=request_urls[db_id],
                )
            elif db_id == "arxiv":
                db_records = _search_arxiv(
                    transport, endpoint, base_url, clean_query,
                    year_from=year_from, year_to=year_to, limit=limit,
                    recorded_urls=request_urls[db_id],
                )
            else:  # pragma: no cover
                raise ValueError(f"未対応 DB: {db_id}")
        except urllib.error.HTTPError as e:
            provider_statuses[db_id] = "error"
            if db_id == "openalex" and e.code == 429:
                note = f"HTTP 429 rate_limited（{OPENALEX_429_HINT}）"
                print(f"注意: {OPENALEX_429_HINT}", file=sys.stderr)
            else:
                label = "rate_limited" if e.code == 429 else redact_free_text(e.reason or "http_error")
                note = f"HTTP {e.code} {label}".strip()
            provider_errors.append({
                "where": db_id,
                "query": clean_query,
                "http_status": e.code,
                "note": note,
            })
            continue
        except Exception as e:
            provider_statuses[db_id] = "error"
            provider_errors.append({
                "where": db_id,
                "query": clean_query,
                "note": f"{type(e).__name__}: {redact_free_text(e)}",
            })
            continue

        if oa_only:
            db_records = [r for r in db_records if r.get("is_oa") is True]

        provider_statuses[db_id] = "ok"
        for rec in db_records:
            prim = _core.redact_logged_url(str(rec["primary_url"]))
            alsos = [
                _core.redact_logged_url(u)
                for u in chain.alternative_links(prim, list(rec.get("oa_urls") or []))  # type: ignore[arg-type]
                if not _core.is_pirate_host(u)
            ]
            hit_entry: dict[str, object] = {
                "title": sanitize_metadata_text(rec.get("title")),
                "url": prim,
            }
            if alsos:
                hit_entry["also"] = alsos
            per_db_hits[db_id].append(hit_entry)
        all_raw.extend(db_records)

    candidates, dedup_stats = deduplicate_records(
        all_raw, now=searched_at, round_num=round_num, query=clean_query
    )
    limits: dict[str, object] = {
        "year_from": year_from,
        "year_to": year_to,
        "oa_only": oa_only,
        "limit": limit,
        "language": None,
    }
    return SearchReport(
        query=clean_query,
        dbs=selected_dbs,
        searched_at=searched_at,
        candidates=candidates,
        dedup_stats=dedup_stats,
        provider_statuses=provider_statuses,
        provider_errors=provider_errors,
        skipped_dbs=skipped_dbs,
        per_db_hits=per_db_hits,
        request_urls=request_urls,
        limits=limits,
    )

def _norm_doi_only(rec: dict[str, object]) -> str | None:
    doi = rec.get("doi")
    if isinstance(doi, str) and doi.strip():
        try:
            return _core.doi_key(doi)
        except ValueError:
            pass
    prim_url = rec.get("primary_url")
    if isinstance(prim_url, str) and prim_url.strip():
        try:
            origin_key = _core.normalize_origin(prim_url)
            if origin_key.startswith("doi:"):
                return origin_key
        except ValueError:
            pass
    return None

def _norm_arxiv_only(rec: dict[str, object]) -> str | None:
    ext = rec.get("external_ids") if isinstance(rec.get("external_ids"), dict) else {}
    arxiv_val = ext.get("arxiv")
    if isinstance(arxiv_val, str) and arxiv_val.strip():
        try:
            return _core.normalize_origin(f"arxiv:{arxiv_val}")
        except ValueError:
            pass
    prim_url = rec.get("primary_url")
    if isinstance(prim_url, str) and prim_url.strip():
        try:
            origin_key = _core.normalize_origin(prim_url)
            if origin_key.startswith("arxiv:"):
                return origin_key
        except ValueError:
            pass
    return None

def _identities_conflict(a: dict[str, object], b: dict[str, object]) -> bool:
    """両者が異なる正規化 DOI または異なる arXiv ID を持つときは別論文とみなす。"""
    a_doi, b_doi = _norm_doi_only(a), _norm_doi_only(b)
    if a_doi is not None and b_doi is not None and a_doi != b_doi:
        return True
    a_arx, b_arx = _norm_arxiv_only(a), _norm_arxiv_only(b)
    if a_arx is not None and b_arx is not None and a_arx != b_arx:
        return True
    return False

def _work_key_rank(wk: str) -> int:
    for idx, prefix in enumerate(("doi:", "arxiv:", "pmid:", "pmcid:", "crid:", "openalex:", "work:")):
        if wk.startswith(prefix):
            return idx
    return 7

def _all_external_lookup_keys(rec: dict[str, object]) -> list[str]:
    keys = _secondary_ext_keys(rec)
    arx = _norm_arxiv_only(rec)
    if arx and arx not in keys:
        keys.append(arx)
    return keys

def _merge_existing_candidate(existing: dict[str, object], incoming: dict[str, object]) -> dict[str, object]:
    """既存 candidates.jsonl の行と再検索行を同一性単位で冪等にマージし、DOI補完時は work_key も昇格させる。"""
    merged = dict(existing)
    merged["publication_type"] = existing.get("publication_type") or incoming.get("publication_type")
    versions: set[str] = set()
    for record in (existing, incoming):
        urls = record.get("version_urls", [])
        if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
            raise ValueError("invalid version URLs")
        versions.update(urls)
    merged["version_urls"] = sorted(versions)
    if len(str(incoming.get("title") or "")) > len(str(merged.get("title") or "")):
        merged["title"] = incoming["title"]
    if not merged.get("authors") and incoming.get("authors"):
        merged["authors"] = incoming["authors"]
    if merged.get("year") is None and type(incoming.get("year")) is int:
        merged["year"] = incoming["year"]
    if len(str(incoming.get("abstract") or "")) > len(str(merged.get("abstract") or "")):
        merged["abstract"] = incoming["abstract"]
    if not merged.get("doi") and incoming.get("doi"):
        merged["doi"] = incoming["doi"]
        merged["primary_url"] = f"https://doi.org/{incoming['doi']}"
    if not merged.get("published") and incoming.get("published"):
        merged["published"] = incoming["published"]
    for attr_name in ("venue", "volume", "issue", "pages", "publisher_hint"):
        if not merged.get(attr_name) and incoming.get(attr_name):
            merged[attr_name] = incoming[attr_name]

    ext_old = dict(merged.get("external_ids") if isinstance(merged.get("external_ids"), dict) else {})
    ext_new = incoming.get("external_ids") if isinstance(incoming.get("external_ids"), dict) else {}
    for k, v in ext_new.items():
        if not ext_old.get(k) and v:
            ext_old[k] = v
    merged["external_ids"] = ext_old

    if not merged.get("primary_url"):
        if ext_old.get("arxiv"):
            merged["primary_url"] = f"https://arxiv.org/abs/{ext_old['arxiv']}"
        elif incoming.get("primary_url"):
            merged["primary_url"] = _core.redact_logged_url(str(incoming["primary_url"]))

    dbs_old = list(merged.get("found_in_dbs") if isinstance(merged.get("found_in_dbs"), list) else [])
    for db_name in incoming.get("found_in_dbs") if isinstance(incoming.get("found_in_dbs"), list) else []:
        if db_name not in dbs_old:
            dbs_old.append(db_name)
    merged["found_in_dbs"] = dbs_old

    prim = str(merged.get("primary_url") or "")
    combined_oa = [
        *(merged.get("oa_urls") if isinstance(merged.get("oa_urls"), list) else []),
        *(incoming.get("oa_urls") if isinstance(incoming.get("oa_urls"), list) else []),
    ]
    oa_clean = [
        _core.redact_logged_url(u)
        for u in chain.alternative_links(prim, combined_oa)
        if not _core.is_pirate_host(u)
    ]
    merged["oa_urls"] = oa_clean
    if incoming.get("is_oa") is True or oa_clean:
        merged["is_oa"] = True

    tdm_old = list(merged.get("tdm_links") if isinstance(merged.get("tdm_links"), list) else [])
    seen_tdm = {str(t.get("url")) for t in tdm_old if isinstance(t, dict) and t.get("url")}
    for t in incoming.get("tdm_links") if isinstance(incoming.get("tdm_links"), list) else []:
        if isinstance(t, dict) and t.get("url") and str(t["url"]) not in seen_tdm:
            red_u = _core.redact_logged_url(str(t["url"]))
            seen_tdm.add(red_u)
            tdm_old.append({"url": red_u, "content_type": str(t.get("content_type") or "application/octet-stream")})
    if tdm_old:
        merged["tdm_links"] = tdm_old

    cited_old = dict(merged.get("cited_by") if isinstance(merged.get("cited_by"), dict) else {})
    cited_new = incoming.get("cited_by") if isinstance(incoming.get("cited_by"), dict) else {}
    for k, v in cited_new.items():
        if type(v) is int:
            cited_old[k] = max(v, cited_old.get(k, 0))
    merged["cited_by"] = cited_old
    if cited_old:
        merged["cited_by_count"] = max(cited_old.values())

    new_pkey = _primary_dedup_key(merged)
    new_tkey = _tertiary_title_key(merged)
    computed_wk = _compute_work_key(new_pkey, ext_old, new_tkey, str(merged.get("primary_url") or ""))
    cur_wk = str(merged.get("work_key") or "")
    if not cur_wk or _work_key_rank(computed_wk) < _work_key_rank(cur_wk):
        merged["work_key"] = computed_wk
    return merged

def _ensure_safe_topic_dir(topic: Path) -> Path:
    if topic.is_symlink():
        raise ValueError(f"topic_dir に symlink は指定できない: {topic}")
    topic.mkdir(parents=True, exist_ok=True)
    return Path(os.path.realpath(topic))

def save_candidates(topic: Path, candidates: list[dict[str, object]]) -> int:
    """<topic_dir>/candidates.jsonl を排他ロック下で読み書きし、3段階同一性で冪等に統合保存する。"""
    real_topic = _ensure_safe_topic_dir(topic)
    cand_path = real_topic / CANDIDATES_FILE
    lock_path = real_topic / f".{CANDIDATES_FILE}.lock"

    with _core.topic_lock(lock_path):
        records: list[dict[str, object]] = []
        by_wk: dict[str, int] = {}
        by_pkey: dict[str, int] = {}
        by_skey: dict[str, int] = {}
        by_tkey: dict[str, int] = {}
        by_ukey: dict[str, int] = {}
        used_names: dict[str, str] = {}

        def index_record(idx: int, rec: dict[str, object]) -> None:
            wk = rec.get("work_key")
            if isinstance(wk, str) and wk:
                by_wk[wk] = idx
            pkey = _primary_dedup_key(rec)
            if pkey:
                by_pkey.setdefault(pkey, idx)
            for sk in _all_external_lookup_keys(rec):
                by_skey.setdefault(sk, idx)
            tkey = _tertiary_title_key(rec)
            if tkey:
                by_tkey.setdefault(tkey, idx)
            prim_url = str(rec.get("primary_url") or "")
            ukey = _core.normalize_url_key(prim_url) if prim_url else ""
            if ukey:
                by_ukey.setdefault(ukey, idx)

        def find_match_idx(rec: dict[str, object]) -> int | None:
            wk = rec.get("work_key")
            if isinstance(wk, str) and wk in by_wk:
                cand_idx = by_wk[wk]
                if not _identities_conflict(records[cand_idx], rec):
                    return cand_idx
            pkey = _primary_dedup_key(rec)
            if pkey and pkey in by_pkey:
                return by_pkey[pkey]
            skeys = _all_external_lookup_keys(rec)
            for sk in skeys:
                cand_idx = by_skey.get(sk)
                if cand_idx is not None and not _identities_conflict(records[cand_idx], rec):
                    return cand_idx
            tkey = _tertiary_title_key(rec)
            if tkey and tkey in by_tkey:
                cand_idx = by_tkey[tkey]
                if not _identities_conflict(records[cand_idx], rec):
                    return cand_idx
            if not pkey and not skeys and not tkey:
                prim_url = str(rec.get("primary_url") or "")
                ukey = _core.normalize_url_key(prim_url) if prim_url else ""
                if ukey and ukey in by_ukey:
                    cand_idx = by_ukey[ukey]
                    if not _identities_conflict(records[cand_idx], rec):
                        return cand_idx
            return None

        if cand_path.is_symlink():
            raise OSError(f"symlink には書かない: {cand_path.name}")
        if cand_path.exists():
            for raw_line in cand_path.read_bytes().split(b"\n"):
                if not raw_line.strip():
                    continue
                try:
                    row = json.loads(raw_line.rstrip(b"\r").decode("utf-8"))
                except ValueError:
                    continue
                if isinstance(row, dict) and isinstance(row.get("work_key"), str):
                    idx = len(records)
                    records.append(row)
                    index_record(idx, row)
                    ename = row.get("expected_source_name")
                    if isinstance(ename, str) and fetch.valid_source_name(ename):
                        used_names[ename] = row["work_key"]

        for item in candidates:
            match_idx = find_match_idx(item)
            if match_idx is not None:
                old_wk = str(records[match_idx].get("work_key") or "")
                merged = _merge_existing_candidate(records[match_idx], item)
                new_wk = str(merged["work_key"])
                if old_wk and old_wk != new_wk and by_wk.get(old_wk) == match_idx:
                    del by_wk[old_wk]
                records[match_idx] = merged
                index_record(match_idx, merged)
                ename = merged.get("expected_source_name")
                if isinstance(ename, str) and fetch.valid_source_name(ename):
                    used_names[ename] = new_wk
            else:
                copied = dict(item)
                wk = str(copied["work_key"])
                base_name = str(copied["expected_source_name"])
                copied["expected_source_name"] = _disambiguate_source_name(base_name, used_names, wk)
                idx = len(records)
                records.append(copied)
                index_record(idx, copied)

        body = "".join(json.dumps(rec, ensure_ascii=False, allow_nan=False) + "\n" for rec in records)
        _core.atomic_write_text(cand_path, body)
    return len(records)
