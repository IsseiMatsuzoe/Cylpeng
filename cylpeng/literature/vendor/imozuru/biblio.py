# Adapted from imozuru, Copyright (c) 2026 MaryCache. MIT; see LICENSE and UPSTREAM.md.
from __future__ import annotations
import hashlib
import re
import unicodedata
import urllib.parse
from . import _core
from . import fetch
_BIDI_CODEPOINTS = frozenset({
    *range(0x202A, 0x202F),
    *range(0x2066, 0x206A),
    0x061C,
    0x200E,
    0x200F,
})
_PRESERVED_FORMAT_CODEPOINTS = frozenset({0x200C, 0x200D, *range(0xFE00, 0xFE10)})
_CITATION_KEY_RE = re.compile(r"^[A-Za-z0-9_:-]{1,64}$")
_BIBTEX_ESCAPE_TABLE = str.maketrans({
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "%": r"\%",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
})
_BIBTEX_VERBATIM_STRIP_TABLE = str.maketrans({
    "\\": "",
    "{": "",
    "}": "",
})

def sanitize_biblio_text(value: object) -> str:
    """制御文字・ESC・Bidi・不可視空白を除去し、ZWJ/ZWNJ/異体字セレクタを保った単一行文字列にする。"""
    if value is None:
        return ""
    out: list[str] = []
    for ch in str(value):
        cp = ord(ch)
        if cp in _PRESERVED_FORMAT_CODEPOINTS:
            out.append(ch)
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
    return " ".join("".join(out).split())

def escape_bibtex(value: object) -> str:
    """サニタイズ後の文字列に対し TeX 特殊10文字を一括エスケープする。"""
    return sanitize_biblio_text(value).translate(_BIBTEX_ESCAPE_TABLE)

def escape_bibtex_verbatim(value: object) -> str:
    """doi/url 用: リンクを壊す _ % & # ~ ^ は保持し、TeX 命令注入の起点となる \\ { } と制御文字のみ除去する。"""
    return sanitize_biblio_text(value).translate(_BIBTEX_VERBATIM_STRIP_TABLE)

def sanitize_ris_value(value: object) -> str:
    """RIS の行頭タグ偽装（\\r・\\n・U+2028・U+2029 による ER/TY 注入）を無害化する。"""
    return sanitize_biblio_text(value)

def safe_canonical_url(doi: object, fallback_url: object) -> str | None:
    """DOI があれば正規 DOI URL を優先し、無ければ http(s)・非海賊版・非プロキシ・秘密除去済みの URL のみ返す。

    機関プロキシ URL（ezproxy / OpenAthens / Shibboleth 等）が fallback_url に入っていても、
    DOI がある文献は https://doi.org/<doi> へ正規化し、DOI 無しなら None を返して公開漏洩を防ぐ。
    """
    norm_doi = fetch.normalize_doi(str(doi or ""))
    if norm_doi:
        return f"https://doi.org/{norm_doi}"
    if not isinstance(fallback_url, str) or not fallback_url.strip():
        return None
    raw = fallback_url.strip()
    try:
        _core.normalize_origin(raw)
        parts = urllib.parse.urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password or _core.is_pirate_host(raw) or _core.is_proxy_host(raw):
        return None
    return _core.redact_logged_url(raw)

def build_citation_key(record: dict[str, object], used_keys: set[str]) -> str:
    """[A-Za-z0-9_:-]{1,64} に厳密適合する一意な引用キーを生成し、衝突時は a, b... を付与する。"""
    authors = record.get("authors") if isinstance(record.get("authors"), list) else []
    first_family = ""
    if authors and isinstance(authors[0], dict):
        first_family = str(authors[0].get("family") or "")
    ascii_author = re.sub(r"[^A-Za-z0-9]+", "", unicodedata.normalize("NFKD", first_family)).lower()[:20]
    if not ascii_author:
        ascii_author = re.sub(r"[^A-Za-z0-9]+", "", str(record.get("expected_source_name") or "").split("-")[0]).lower()[:16] or "ref"

    raw_year = record.get("year")
    pub = str(record.get("published") or "")
    if type(raw_year) is int and 1000 <= raw_year <= 9999:
        year_part = str(raw_year)
    elif len(pub) >= 4 and pub[:4].isascii() and pub[:4].isdigit():
        year_part = pub[:4]
    else:
        year_part = "nd"

    title = str(record.get("title") or "")
    ascii_words = [w.lower() for w in re.findall(r"[A-Za-z0-9]{3,}", unicodedata.normalize("NFKD", title))]
    if ascii_words:
        title_part = ascii_words[0][:18]
    else:
        seed = str(record.get("work_key") or record.get("doi") or record.get("primary_url") or title)
        title_part = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]

    base = f"{ascii_author}_{year_part}_{title_part}"[:58]
    base = re.sub(r"[^A-Za-z0-9_:-]", "_", base).strip("_") or "ref_nd"

    if base not in used_keys:
        assert _CITATION_KEY_RE.fullmatch(base)
        used_keys.add(base)
        return base

    for code in range(ord("a"), ord("z") + 1):
        cand = f"{base}{chr(code)}"
        if cand not in used_keys:
            assert _CITATION_KEY_RE.fullmatch(cand)
            used_keys.add(cand)
            return cand
    seq = 2
    while True:
        cand = f"{base[:56]}_{seq}"
        if cand not in used_keys:
            assert _CITATION_KEY_RE.fullmatch(cand)
            used_keys.add(cand)
            return cand
        seq += 1

def format_bibtex_entry(record: dict[str, object], citation_key: str) -> str:
    """単一書誌レコードから TeX インジェクション無害化済みの BibTeX エントリ文字列を組む。"""
    if not _CITATION_KEY_RE.fullmatch(citation_key):
        raise ValueError(f"不正な引用キー: {citation_key!r}")
    venue = sanitize_biblio_text(record.get("venue"))
    entry_type = "article" if venue and record.get("publication_type") == "journal-article" else "misc"

    fields: list[tuple[str, str]] = []
    title = escape_bibtex(record.get("title") or record.get("expected_source_name") or citation_key)
    fields.append(("title", title))

    authors_raw = record.get("authors") if isinstance(record.get("authors"), list) else []
    author_strs: list[str] = []
    for au in authors_raw:
        if not isinstance(au, dict):
            continue
        fam = escape_bibtex(au.get("family"))
        giv = escape_bibtex(au.get("given"))
        if fam:
            author_strs.append(f"{fam}, {giv}" if giv else fam)
    if author_strs:
        fields.append(("author", " and ".join(author_strs)))

    if venue:
        fields.append(("journal" if entry_type == "article" else "howpublished", escape_bibtex(venue)))

    year = record.get("year")
    pub = sanitize_biblio_text(record.get("published"))
    if type(year) is int and 1000 <= year <= 9999:
        fields.append(("year", str(year)))
    elif len(pub) >= 4 and pub[:4].isascii() and pub[:4].isdigit():
        fields.append(("year", pub[:4]))

    for bib_key, rec_key in (("volume", "volume"), ("number", "issue"), ("pages", "pages")):
        val = escape_bibtex(record.get(rec_key))
        if val:
            fields.append((bib_key, val))

    norm_doi = fetch.normalize_doi(str(record.get("doi") or ""))
    if norm_doi:
        clean_doi = escape_bibtex_verbatim(norm_doi)
        if clean_doi:
            fields.append(("doi", clean_doi))

    safe_url = safe_canonical_url(norm_doi or None, record.get("primary_url"))
    if safe_url:
        clean_url = escape_bibtex_verbatim(safe_url)
        if clean_url:
            fields.append(("url", clean_url))

    abstract = escape_bibtex(record.get("abstract"))
    if abstract:
        fields.append(("abstract", abstract))

    lines = [f"@{entry_type}{{{citation_key},"]
    for idx, (k, v) in enumerate(fields):
        comma = "," if idx < len(fields) - 1 else ""
        lines.append(f"  {k} = {{{v}}}{comma}")
    lines.append("}")
    return "\n".join(lines)

def format_ris_entry(record: dict[str, object]) -> str:
    """単一書誌レコードから改行タグ注入を無害化した RIS エントリ文字列を組む。"""
    venue = sanitize_ris_value(record.get("venue"))
    ris_type = "JOUR" if venue and record.get("publication_type") == "journal-article" else "GEN"
    lines = [f"TY  - {ris_type}"]

    title = sanitize_ris_value(record.get("title") or record.get("expected_source_name") or "Untitled")
    if title:
        lines.append(f"TI  - {title}")

    authors_raw = record.get("authors") if isinstance(record.get("authors"), list) else []
    for au in authors_raw:
        if not isinstance(au, dict):
            continue
        fam = sanitize_ris_value(au.get("family"))
        giv = sanitize_ris_value(au.get("given"))
        if fam:
            lines.append(f"AU  - {fam}, {giv}" if giv else f"AU  - {fam}")

    year = record.get("year")
    pub = sanitize_ris_value(record.get("published"))
    if type(year) is int and 1000 <= year <= 9999:
        lines.append(f"PY  - {year}")
    elif len(pub) >= 4 and pub[:4].isascii() and pub[:4].isdigit():
        lines.append(f"PY  - {pub[:4]}")
    if pub:
        lines.append(f"DA  - {pub}")

    if venue:
        lines.append(("JO" if ris_type == "JOUR" else "T2") + f"  - {venue}")
    vol = sanitize_ris_value(record.get("volume"))
    if vol:
        lines.append(f"VL  - {vol}")
    iss = sanitize_ris_value(record.get("issue"))
    if iss:
        lines.append(f"IS  - {iss}")

    pages = sanitize_ris_value(record.get("pages"))
    if pages:
        if "-" in pages:
            sp, _, ep = pages.partition("-")
            if sp.strip():
                lines.append(f"SP  - {sp.strip()}")
            if ep.strip():
                lines.append(f"EP  - {ep.strip()}")
        else:
            lines.append(f"SP  - {pages}")

    norm_doi = fetch.normalize_doi(str(record.get("doi") or ""))
    if norm_doi:
        lines.append(f"DO  - {sanitize_ris_value(norm_doi)}")

    safe_url = safe_canonical_url(norm_doi or None, record.get("primary_url"))
    if safe_url:
        lines.append(f"UR  - {sanitize_ris_value(safe_url)}")

    abstract = sanitize_ris_value(record.get("abstract"))
    if abstract:
        lines.append(f"AB  - {abstract}")

    lines.append("ER  - ")
    return "\n".join(lines)
