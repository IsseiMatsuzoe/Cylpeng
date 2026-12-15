# Adapted from imozuru, Copyright (c) 2026 MaryCache. MIT; see LICENSE and UPSTREAM.md.
import bisect
import codecs
import contextlib
import email.utils
import functools
import gzip
import http.client
import io
import os
import random
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from . import _core
MIN_TEXT_CHARS = 3000
MIN_HTML_CHARS = 1000
CJK_RATIO_FOR_PDF = 0.3
_CJK = re.compile(r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")
MAX_BYTES = 40_000_000
TOOL_TIMEOUT = 300
WALL_PATTERNS = (
    "404 not found",
    "page not found",
    "access denied",
    "you do not currently have access",
    "sign in to continue",
    "log in to continue",
    "enable javascript",
    "are you a robot",
    "captcha",
    # Anubis（ボット除けの計算をさせるページ）。HAL などが使う。中身の無い 1,000 字ほどのページが
    # HTML の下限を越えて OK になった（2026-10-20）
    "you're not a bot",
    # 中国語（簡体・繁体）・韓国語・独・仏・西・葡・露・アラビア語の、ログイン壁・404・アクセス拒否。
    # 通常の本文に紛れにくい、ページ全体の状態を告げる言い回しだけを選ぶ（小文字で照合するため、小文字で記入する）
    "您访问的页面不存在", "您訪問的頁面不存在", "请登录后查看", "請登入後查看", "请先登录", "請先登入",
    "访问被拒绝", "存取被拒絕",
    "페이지를 찾을 수 없습니다", "로그인이 필요합니다", "접근이 거부되었습니다",
    "seite nicht gefunden", "zugriff verweigert", "bitte melden sie sich an, um fortzufahren",
    "page introuvable", "accès refusé", "veuillez vous connecter pour continuer",
    "página no encontrada", "acceso denegado", "inicia sesión para continuar",
    "página não encontrada", "acesso negado",
    "страница не найдена", "доступ запрещён", "доступ запрещен", "войдите, чтобы продолжить",
    "الصفحة غير موجودة", "تم رفض الوصول",
)
CHALLENGE_PATTERNS = (
    "just a moment...",
    "checking your browser",
    "verify you are human",
    "cf-chl",
    "enable javascript and cookies to continue",
    "attention required! | cloudflare",
    "しばらくお待ちください",
    # Anubis のボット確認ページ（OpenEdition・Heidelberg など）。本文の語としては現れにくい、
    # 画面の見出しとフッターの定型文だけを選ぶ。単体の「anubis」は神の名や記事の題材として本文に出るため使わない。
    # 見出しは「'」と「’」の両方で出るため、どちらでも当たるようにする
    "making sure you're not a bot", "making sure you’re not a bot",
    "protected by anubis",
    "has set up anubis to protect",
    # Cloudflare などの確認画面の各国語版
    "确认您是真人", "確認您是真人", "请完成安全验证", "請完成安全驗證",
    "bestätigen sie, dass sie ein mensch sind",
    "vérifiez que vous êtes humain", "vérification de sécurité en cours",
    "verifica que eres humano", "verificando que eres humano",
    "подтвердите, что вы человек", "подтвердите, что вы не робот",
)
RETRYABLE_HTTP_STATUS = frozenset({429, 503, 504})
MAX_TRANSIENT_RETRIES = 2
RETRY_BASE_SECONDS = 1.0
RETRY_MAX_WAIT_SECONDS = 15.0
DOWNLOAD_DEADLINE_SECONDS = 120.0
_sleep = time.sleep

class _Redirect308(urllib.request.HTTPRedirectHandler):
    """Python 3.10 でも 308 の転送をたどる。

    3.10 の HTTPRedirectHandler は http_error_308 を持たず、redirect_request も 308 をはねる
    （どちらも 3.11 で足された）。308 は 307 と同じく「同じメソッドのまま別の URL へ」なので、
    307 として扱わせる。3.11 以降では動きは変わらない（openhands.dev などが 308 を返す・#3）。
    """

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # 転送の応答の本体は読まずに閉じる。素の http_error_302 は次へ進む前に本体を最後まで
        # 読むので、大きな本体を付けた転送で MAX_BYTES の上限を素通りする（3.12 の実装で確認）
        fp.close()
        problem = url_problem(newurl)
        if problem:
            raise UnsafeURL(f"転送先 {newurl}: {problem}")
        # 呼び手が転送先を限る（Wayback は web.archive.org の保存版だけ）。転送を重ねても同じ制限を引き継ぐ
        guard = getattr(req, "imozuru_redirect_guard", None)
        if guard is not None and not guard(newurl):
            raise UnsafeURL(f"転送先 {newurl}: 許された宛先の外")
        redirected = super().redirect_request(req, fp, 307 if code == 308 else code, msg, headers, ascii_url(newurl))
        if redirected is not None and guard is not None:
            redirected.imozuru_redirect_guard = guard
        return redirected
CONNECT_TRY_SECONDS = 10

def _connect_order(addrs: list[str]) -> list[str]:
    """OS が先に返した種類から、IPv6 と IPv4 を交互に並べる（RFC 8305 の4節）。

    片方の種類に経路が無くても、もう片方を2番目に試せる。
    """
    v6 = [a for a in addrs if ":" in a]
    v4 = [a for a in addrs if ":" not in a]
    first, second = (v6, v4) if addrs and ":" in addrs[0] else (v4, v6)
    order = []
    for i in range(max(len(first), len(second))):
        order += first[i:i + 1] + second[i:i + 1]
    return order

def _real_timeout(timeout):
    """既定の timeout の印を、いま使われる秒数（None は待ち続ける）に置き換える。"""
    return socket.getdefaulttimeout() if timeout is socket._GLOBAL_DEFAULT_TIMEOUT else timeout

def _dial(ip: str, port: int, timeout, source_address):
    """確かめた IP へつなぐ。テストはここを差し替える。"""
    return socket.create_connection((ip, port), timeout, source_address)

def _pinned_connection(host: str, port: int, timeout, source_address):
    """つなぐ直前に名前を引き直し、確かめた IP へそのままつなぐ。

    url_problem で名前を引いてから urllib がつなぐまでの間に、引き先を 127.0.0.1 などへ
    変えられると検査をすり抜ける（DNS rebinding）。つなぐ時に引いた結果をもう一度確かめ、
    その IP にじかにつなぐので、検査した宛先と実際の宛先がずれない。HTTPS の証明書の確認と
    SNI はホスト名のまま行われる。
    プロキシを通すときは名前をプロキシが引くので、この固定では DNS rebinding を防げない。
    """
    try:
        addrs = list(resolve(host))
    except (OSError, UnicodeError, ValueError) as e:
        raise UnsafeURL(f"ホストを引けない（{e}）")
    hit = _core.check_resolved_ips(host, addrs)
    if hit is not None:
        raise UnsafeURL(f"つなぐ直前に引いた先が手元や内側の宛先（{hit[0]}）だった")
    err = None
    full = _real_timeout(timeout)
    order = _connect_order(addrs)
    cut = []
    for i, addr in enumerate(order):
        short = i < len(order) - 1 and (full is None or full > CONNECT_TRY_SECONDS)
        try:
            sock = _dial(addr, port, CONNECT_TRY_SECONDS if short else timeout, source_address)
        except TimeoutError as e:
            err = e
            if short:
                cut.append(addr)
            continue
        except OSError as e:
            err = e
            continue
        if short:
            # create_connection は待ち時間をそのままソケットに残す。つないだあとの読み込みは元の timeout で待つ
            sock.settimeout(full)
        return sock
    # 短く待って切った宛先は、ほかが全部だめだったときだけ元の timeout で待ち直す。10秒より遅くつながる宛先を失わない
    for addr in cut:
        try:
            return _dial(addr, port, timeout, source_address)
        except OSError as e:
            err = e
    raise err or OSError(f"{host} の宛先が無い")

class _PinnedMixin:
    """接続を _pinned_connection で作る。プロキシを通すとき（CONNECT）はプロキシへ素直につなぐ。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = self._pinned_create

    def _pinned_create(self, address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None):
        if self._tunnel_host:
            return socket.create_connection(address, timeout, source_address)
        return _pinned_connection(address[0], address[1], timeout, source_address)

class _PinnedHTTPConnection(_PinnedMixin, http.client.HTTPConnection):
    pass

class _PinnedHTTPSConnection(_PinnedMixin, http.client.HTTPSConnection):
    pass

class _PinnedHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        if req.has_proxy():
            return self.do_open(http.client.HTTPConnection, req)
        return self.do_open(_PinnedHTTPConnection, req)

class _PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        kwargs = {"context": self._context}
        if hasattr(self, "_check_hostname"):  # 3.11 まで
            kwargs["check_hostname"] = self._check_hostname
        return self.do_open(_PinnedHTTPSConnection, req, **kwargs)
_OPENER = urllib.request.build_opener(_Redirect308, _PinnedHTTPHandler, _PinnedHTTPSHandler)

class UnsafeURL(Exception):
    """取りに行ってはいけない URL。呼び手はほかの取得の失敗と同じく FAIL にする。"""

def resolve(host: str) -> list[str]:
    """ホスト名を引いて IP アドレスを返す。テストはここを差し替える。

    OS が返した順（IPv6 と IPv4 のどちらを先に試すか）を保つ。_pinned_connection はこの順の先頭の種類から、
    IPv6 と IPv4 を交互につなぐ。
    """
    return list(dict.fromkeys(info[4][0] for info in socket.getaddrinfo(host, None)))

def url_problem(url: str) -> str | None:
    """取りに行ってはいけない URL なら理由を、よければ None を返す。判定の本体は _core.check_url_safety。

    名前を引く resolve はここに残す。テストが fetch.resolve を差し替えて、DNS を使わずに検査できるため。
    """
    return _core.check_url_safety(url, resolver=lambda host: resolve(host))

def ascii_url(url: str) -> str:
    """パス・クエリを % で符号化し、国際化ドメイン名を Punycode にする（_core.ascii_url）。"""
    return _core.ascii_url(url)
BROWSER_UA = "Mozilla/5.0 imozuru"

def _parse_retry_after(value: str | None) -> float | None:
    """Retry-After ヘッダを待ち秒数へ直す。解釈できなければ None を返す。"""
    if not value:
        return None
    raw = value.strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        dt = email.utils.parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return max(0.0, (dt - datetime.now(timezone.utc)).total_seconds())

def _retry_wait(attempt: int, retry_after: float | None) -> float | None:
    """次の再試行までの待ち秒数。上限を超える Retry-After は待たずに打ち切る（None）。"""
    if retry_after is not None:
        return None if retry_after > RETRY_MAX_WAIT_SECONDS else retry_after
    # 指数バックオフにジッターを掛け、複数件の再試行が同じ時刻へ集中しないようにする。
    delay = RETRY_BASE_SECONDS * (2 ** attempt) * random.uniform(0.5, 1.5)
    return min(RETRY_MAX_WAIT_SECONDS, delay)

def _is_retryable_url_error(err: Exception) -> bool:
    """タイムアウトに起因する URLError かどうか。DNS 失敗や接続拒否は再試行しない。"""
    return isinstance(err, TimeoutError) or (
        isinstance(err, urllib.error.URLError) and isinstance(err.reason, (TimeoutError, socket.timeout))
    )
_LAST_RETRIED = 0
_GZIP_MISDELIVERY_TYPES = ("text/", "html", "xml", "json")

def _decompress_gzip_bounded(raw: bytes, max_bytes: int = MAX_BYTES) -> bytes:
    """gzip を展開する。展開後が max_bytes を超えるものと、壊れたものは ValueError にする。

    圧縮したままの大きさは MAX_BYTES で見ているが、gzip は数十 KB が数 GB に膨らむ（gzip bomb）。
    max_bytes + 1 バイトまでしか読まないため、膨らむ本体でもメモリを使い切らない。
    壊れた gzip をそのまま返すと、化けた生バイトが文字化けの本文として OK になる。
    """
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
            out = gz.read(max_bytes + 1)
    except (gzip.BadGzipFile, EOFError, OSError, zlib.error) as e:
        raise ValueError("gzip の展開に失敗した") from e
    if len(out) > max_bytes:
        raise ValueError(f"展開後の本体が {max_bytes:,} バイトを超える")
    return out

def _needs_gzip_decode(headers, ctype: str, body: bytes) -> bool:
    """本体を gzip として展開すべきか。Content-Encoding の宣言か、宣言の無い誤配信の兆候で決める。"""
    tokens = {t.strip() for t in (headers.get("Content-Encoding", "") or "").lower().split(",")}
    if tokens & {"gzip", "x-gzip"}:
        return True
    # 宣言が無くても先頭が gzip のマジックバイトで、型がテキスト系なら、サーバーの付け忘れとみて試す
    return body[:2] == b"\x1f\x8b" and any(t in ctype.lower() for t in _GZIP_MISDELIVERY_TYPES)

def _download_impl(
    url: str,
    user_agent: str = BROWSER_UA,
    *,
    retries: int = MAX_TRANSIENT_RETRIES,
    deadline_seconds: float = DOWNLOAD_DEADLINE_SECONDS,
    redirect_guard: Callable[[str], bool] | None = None,
    final_url_out: list[str] | None = None,
) -> tuple[bytes, str]:
    global _LAST_RETRIED
    _LAST_RETRIED = 0
    problem = url_problem(url)
    if problem:
        raise UnsafeURL(problem)
    deadline = time.monotonic() + max(1.0, deadline_seconds)
    req = urllib.request.Request(ascii_url(url), headers={"User-Agent": user_agent})
    if redirect_guard is not None:
        req.imozuru_redirect_guard = redirect_guard
    for attempt in range(max(0, retries) + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("取得の期限を超えた")
        timeout = min(90.0, max(1.0, remaining))
        try:
            with _OPENER.open(req, timeout=timeout) as res:
                body = res.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError(f"本体が {MAX_BYTES:,} バイトを超える")
                if isinstance(res.length, int) and res.length > 0:
                    raise ValueError("本体が途中で切れた")
                ctype = res.headers.get("Content-Type", "")
                if _needs_gzip_decode(res.headers, ctype, body):
                    # 引数で MAX_BYTES を渡す（既定値は定義時に固定されるため）
                    body = _decompress_gzip_bounded(body, MAX_BYTES)
                _LAST_RETRIED = attempt
                if final_url_out is not None:
                    final_url_out.append(res.geturl())  # 転送をたどった末の URL
                return body, ctype
        except urllib.error.HTTPError as e:
            retry_after = _parse_retry_after(e.headers.get("Retry-After") if e.headers else None)
            if e.code not in RETRYABLE_HTTP_STATUS or attempt >= retries:
                raise
            wait = _retry_wait(attempt, retry_after)
            if wait is None or time.monotonic() + wait >= deadline:
                raise
            e.close()
            _sleep(wait)
        except (TimeoutError, urllib.error.URLError) as e:
            if not _is_retryable_url_error(e) or attempt >= retries:
                raise
            wait = _retry_wait(attempt, None)
            if wait is None or time.monotonic() + wait >= deadline:
                raise
            _sleep(wait)
    raise TimeoutError("取得の再試行上限に達した")

def download(
    url: str,
    user_agent: str = BROWSER_UA,
    *,
    retries: int = MAX_TRANSIENT_RETRIES,
    deadline_seconds: float = DOWNLOAD_DEADLINE_SECONDS,
    redirect_guard: Callable[[str], bool] | None = None,
    final_url_out: list[str] | None = None,
) -> tuple[bytes, str]:
    """URL を取りに行き、本体と Content-Type を返す。

    MAX_BYTES を超える本体や、Content-Length に届かずに切れた本体は、取得ごと失敗にする。
    Content-Encoding が gzip の本体は展開してから返す（展開後も MAX_BYTES で見る）。
    切れた原文を OK として残すと、後ろの部分を引用できないのに「原文に無い」と読み違える。
    read(n) は接続が途中で切れても例外を出さないので、残りの長さ（res.length）で確かめる。
    HTTP 429/503/504 とタイムアウトだけ、期限と回数の上限内でジッター付き再試行する。
    retries と deadline_seconds は、再試行しない・短い期限で諦める呼び手（Wayback）が上書きする。
    redirect_guard は、転送先の URL を受けて、たどってよいかを返す関数。偽なら UnsafeURL で止め、転送先へつながない。
    final_url_out に、取れたときの最終の URL（転送をたどった末）を 1 件追加する。
    """
    return _download_impl(url, user_agent, retries=retries, deadline_seconds=deadline_seconds,
                          redirect_guard=redirect_guard, final_url_out=final_url_out)
_CHARSET_ALIASES = {"shift_jis": "cp932", "shift-jis": "cp932", "sjis": "cp932", "x-sjis": "cp932",
                    "windows-31j": "cp932", "ms_kanji": "cp932"}
_DOCUMENT_CODECS = {codecs.lookup(n).name for n in (
    "utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be",
    "ascii", "cp932", "shift_jis", "euc_jp", "euc_jis_2004", "iso2022_jp", "iso2022_jp_2",
    "gb2312", "gbk", "gb18030", "big5", "big5hkscs", "euc_kr", "cp949", "iso2022_kr",
    "latin-1", "iso8859_2", "iso8859_3", "iso8859_4", "iso8859_5", "iso8859_6", "iso8859_7",
    "iso8859_8", "iso8859_9", "iso8859_10", "iso8859_13", "iso8859_14", "iso8859_15", "iso8859_16",
    "cp1250", "cp1251", "cp1252", "cp1253", "cp1254", "cp1255", "cp1256", "cp1257", "cp1258",
    "koi8_r", "koi8_u", "mac_roman", "tis_620", "cp874")}
_BOMS = ((codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
         (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16"))

def _declared_charsets(body: bytes, ctype: str) -> list[str]:
    """Content-Type と HTML の meta が名乗る文字コードを、この順に返す。"""
    found = re.findall(r"charset\s*=\s*[\"']?([\w.:-]+)", ctype or "", re.I)
    # meta はファイルの頭に置かれる決まり（HTML 仕様で先頭 1024 バイト以内）。余裕を見て 4096 まで見る
    found += re.findall(rb"<meta[^>]*charset\s*=\s*[\"']?([\w.:-]+)", body[:4096], re.I)
    names = [(n.decode("ascii", "ignore") if isinstance(n, bytes) else n).lower() for n in found]
    return [_CHARSET_ALIASES.get(n, n) for n in names]
_LANG_CODECS: dict[str, tuple[str, ...]] = {
    "zh-tw": ("big5hkscs", "big5", "gb18030"), "zh-hk": ("big5hkscs", "big5", "gb18030"),
    "zh-mo": ("big5hkscs", "big5", "gb18030"), "zh-hant": ("big5hkscs", "big5", "gb18030"),
    "zh": ("gb18030", "gbk"), "zh-cn": ("gb18030", "gbk"), "zh-sg": ("gb18030", "gbk"),
    "zh-hans": ("gb18030", "gbk"),
    "ko": ("cp949", "euc_kr"),
    "ru": ("cp1251", "koi8_r", "koi8_u"), "uk": ("cp1251", "koi8_r", "koi8_u"),
    "bg": ("cp1251", "koi8_r", "koi8_u"),
    "ar": ("cp1256",), "he": ("cp1255",), "th": ("cp874",), "tr": ("cp1254",), "vi": ("cp1258",),
    "pl": ("cp1250",), "cs": ("cp1250",), "hu": ("cp1250",), "ro": ("cp1250",),
    "el": ("cp1253",),
    "en": ("cp1252", "latin-1"),
    "de": ("cp1252", "latin-1"), "fr": ("cp1252", "latin-1"), "es": ("cp1252", "latin-1"),
    "pt": ("cp1252", "latin-1"), "it": ("cp1252", "latin-1"), "nl": ("cp1252", "latin-1"),
    "ja": ("cp932", "euc_jp"),
}
_HTML_LANG = re.compile(rb"<html\b[^>]*?(?<![\w-])lang\s*=\s*[\"']?([A-Za-z0-9_-]+)", re.I)
_META_TAG = re.compile(rb"<meta\b[^>]*>", re.I)
_META_CONTENT_LANGUAGE = re.compile(rb"http-equiv\s*=\s*[\"']?content-language", re.I)
_META_CONTENT = re.compile(rb"[\s\"']content\s*=\s*[\"']?([A-Za-z0-9_-]+)", re.I)

def _declared_lang_codecs(body: bytes) -> list[str]:
    """HTML の lang と Content-Language の名乗りから、その言語の文字コードの候補を返す。

    文字コードの名乗りが無い古い中国語・韓国語・ロシア語などのページを、UTF-8 や日本語の文字コードで
    無理に読んで化けるのを避ける。名乗りはページを書いた他人が決めるため、ここでは候補を並べるだけにして、
    decode_text が _DOCUMENT_CODECS で絞る。ファイルの頭だけを見るのは、_declared_charsets と同じ理由。
    """
    head = body[:4096]
    tags = [m.group(1) for m in _HTML_LANG.finditer(head)]
    # meta は http-equiv と content のどちらが先に記述されてもよいため、タグごとに両方を探す
    for meta in _META_TAG.findall(head):
        if _META_CONTENT_LANGUAGE.search(meta):
            tags += [m.group(1) for m in _META_CONTENT.finditer(meta)]
    found: list[str] = []
    for tag in tags:
        name = tag.decode("ascii", "ignore").lower().replace("_", "-")
        # 完全なタグ（zh-hant-tw）→ 先頭2つ（zh-hant）→ 言語だけ（zh）の順に引く
        parts = name.split("-")
        keys = [name] + (["-".join(parts[:2])] if len(parts) > 2 else []) + [parts[0]]
        for key in keys:
            if key in _LANG_CODECS:
                found += [c for c in _LANG_CODECS[key] if c not in found]
                break
    return found

def decode_text(body: bytes, ctype: str = "") -> str:
    """本文を、書かれている文字コードで文字にする。

    いつも UTF-8 で読んでいたため、Shift_JIS の日本語記事が U+FFFD の羅列になって中身が消えた
    （pju-hoge さんのフォークで見つかった・2026-10-15）。名乗りは嘘のこともあるので、
    BOM → UTF-8 → 名乗った文字コード → 日本語の定番の順に「化けずに読めるか」で試し、最初に通ったものを使う。
    どれも通らなければ、置換文字のいちばん少ないものを採る。

    UTF-8 を名乗りより先に試すのは、latin-1 のようにどんな並びでも読めてしまう名乗りがあるため。
    UTF-8 の文法に合う並びは、ほかの文字コードの文章からはまず偶然には生まれない。
    名乗りはページを書いた他人が決めるので、_DOCUMENT_CODECS に無いものは飛ばす
    （zlib_codec と名乗るだけで fetch.py が LookupError で止まった・2026-10-20 のレビュー）。
    """
    for bom, codec in _BOMS:
        if body.startswith(bom):
            try:
                return body.decode(codec)
            except UnicodeError:
                break
    candidates = []
    # 言語の名乗りからの候補は、文字コードの名乗りの後ろ・汎用の候補の前。汎用の候補は、名乗りが
    # 何も無いページの最後の手段（gb18030・cp949・cp1252 は前の候補が全部外れたときだけ試す）
    for name in ["utf-8", *_declared_charsets(body, ctype), *_declared_lang_codecs(body),
                 "cp932", "euc_jp", "gb18030", "cp949", "cp1252"]:
        try:
            info = codecs.lookup(name)
        except LookupError:  # 知らない名乗り（x-user-defined など）は飛ばす
            continue
        if info.name not in _DOCUMENT_CODECS:
            continue
        if info.name not in candidates:
            candidates.append(info.name)
    for codec in candidates:
        try:
            return body.decode(codec)
        except UnicodeError:
            continue
    decoded = []
    for codec in candidates:
        try:
            decoded.append(body.decode(codec, errors="replace"))
        except UnicodeError:  # idna など、置き換えでも読めない文字コードがある
            continue
    return min(decoded, key=lambda t: t.count("�"))

def mostly_cjk(text: str) -> bool:
    """本文の空白以外の字のうち、和文の字の割合が CJK_RATIO_FOR_PDF を超えるか。"""
    chars = re.sub(r"\s", "", text)
    return bool(chars) and len(_CJK.findall(chars)) / len(chars) > CJK_RATIO_FOR_PDF

def missing(*commands: str) -> list[str]:
    """手元に無い外部コマンドの名前を返す。無いまま呼ぶと FileNotFoundError で止まるため。"""
    return [c for c in commands if shutil.which(c) is None]

def run_tool(cmd: list[str], capture_output: bool = False, **kwargs) -> subprocess.CompletedProcess | None:
    """外のコマンドを TOOL_TIMEOUT 秒の上限つきで動かす。上限を超えたら子の処理ごと止めて None を返す。

    subprocess.run の timeout は、直接動かしたコマンドしか止めない。Windows で ax や yt-dlp が
    .cmd を経由して動くと、孫の処理が出力の管をつかんだまま残り、run が戻らなくなる
    （2026-10-20 の2回目のレビュー）。新しい組で動かし、時間切れのときは組ごと止める。
    """
    if capture_output:
        kwargs["stdout"] = kwargs["stderr"] = subprocess.PIPE
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    with subprocess.Popen(cmd, **kwargs) as proc:
        try:
            out, err = proc.communicate(timeout=TOOL_TIMEOUT)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            return None
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)

def _kill_tree(proc: subprocess.Popen) -> None:
    """proc と、そこから動いた処理をまとめて止める。管は読まない（孫がつかんでいると戻らない）。"""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.wait()
PDFMINER = ("import sys\nfrom pdfminer.high_level import extract_text\nfrom pdfminer.layout import LAParams\n"
            "with open(sys.argv[2], 'w', encoding='utf-8', newline='\\n') as f:\n"
            "    f.write(extract_text(sys.argv[1], laparams=LAParams(boxes_flow=None)))\n")

@functools.lru_cache(maxsize=None)
def has_pdfminer() -> bool:
    """文字にするときと同じ子の処理で、pdfminer.six を読み込めるか。
    この処理の中で調べると、-I で動かしたときに pip install --user で入れたものが見えない"""
    with _scratch_cwd():
        done = run_tool([sys.executable, "-I", "-c", "import pdfminer.high_level"], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, cwd=Path(__file__).resolve().parent)
    return done is not None and done.returncode == 0

@contextlib.contextmanager
def _scratch_cwd():
    """空の一時フォルダを作り、この間だけ処理の作業フォルダをそこへ移す。使う側は一時フォルダの名前を受け取る。

    道具の有無を調べる呼び出し（pdftotext -v・pdfminer.six の読み込み）は、cwd を渡すだけでは足りない。
    run_tool を差し替えた偽物は cwd を無視し、引数の最後の名前のファイルを手元に作ってしまう。
    作業フォルダ自体を移しておけば、偽物の書き込みも一時フォルダの中で済み、片付けで消える。
    """
    with tempfile.TemporaryDirectory() as tmp:
        try:
            before = os.getcwd()
        except OSError:
            before = None  # 作業フォルダが消えている。移さず、戻しもしない
        if before is not None:
            os.chdir(tmp)
        try:
            yield tmp
        finally:
            if before is not None:
                os.chdir(before)

@functools.lru_cache(maxsize=None)
def is_poppler_pdftotext() -> bool:
    """PATH の pdftotext が Poppler 版か。Xpdf 版なら False。

    Xpdf の pdftotext（Git for Windows に入っているもの）は、日本語などの CID フォントを
    日本語フォントの対応表なしでは読めず、ギリシャ文字・アラビア文字・結合記号が混ざった文字化けを返す（Issue #28）。
    `-v` の版の出力に poppler の名前があるかで見分ける（Xpdf は stderr に出す）。
    作業フォルダを新しい空の一時フォルダにするのは、テストの偽の pdftotext がフォルダに書き込まないため。
    出力が空か、動かせなかったときは判断できないため、これまでどおり使う側（True）にする。
    """
    try:
        with _scratch_cwd() as tmp:
            done = run_tool(["pdftotext", "-v"], capture_output=True, encoding="utf-8", errors="replace", cwd=tmp)
    except OSError:
        return True
    if done is None:
        return True
    printed = f"{done.stdout}\n{done.stderr}" if (done.stdout or done.stderr) else ""
    return not printed.strip() or "poppler" in printed.lower()

def _pdftotext_command(pdf: Path, out: Path) -> list[str]:
    # Xpdf の pdftotext（Git for Windows に入っている）は既定で Latin-1 を出すため、
    # -enc UTF-8 で出力の文字コードを決める。poppler の pdftotext も同じ引数を受け付ける（#3）
    return ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), str(out)]

def _pdfminer_command(pdf: Path, out: Path) -> list[str]:
    # 子の処理の作業フォルダは、取ってきたファイルの無いこのスクリプトのフォルダにする。
    # python -c は作業フォルダから先に読み込むため、ダウンロードの隣で動かさない
    return [sys.executable, "-I", "-c", PDFMINER, str(pdf), str(out)]

def pdf_text_command(pdf: Path, out: Path) -> list[str] | None:
    """PDF を文字にするコマンド。pdftotext が無ければ pdfminer.six を使う。どちらも無ければ None。

    poppler を入れられない環境（sudo が使えない WSL など）でも、pip で入る pdfminer.six なら
    文字の層がある PDF まで読める（#15）。行の切れ方は pdftotext と違うが、抜き書きの照合は
    同じ .txt に対して行うため困らない。文字の層が無い PDF の OCR は pdftoppm が必要なまま。
    pdftotext が Xpdf 版で、pdfminer.six（か pdf2txt.py）もあるときは、pdfminer.six を先にする。
    Xpdf は日本語の PDF を文字化けさせる（Issue #28）。Xpdf しか無いときは、前と同じく pdftotext を使う
    """
    if not missing("pdftotext") and (is_poppler_pdftotext() or not (has_pdfminer() or has_pdf2txt())):
        return _pdftotext_command(pdf, out)
    if has_pdfminer():
        return _pdfminer_command(pdf, out)
    if has_pdf2txt():
        return ["pdf2txt.py", "-o", str(out), str(pdf)]
    return None

def has_pdf2txt() -> bool:
    """pdfminer.six のコマンド pdf2txt.py を使えるか。pipx などで、コマンドだけ PATH にあることがある。
    Windows は .py を直接は動かせないので使わない"""
    return os.name != "nt" and not missing("pdf2txt.py")

def _alternate_pdf_text_command(primary: list[str], pdf: Path, out: Path) -> list[str] | None:
    """主の抽出器と別の道具で、同じ PDF を文字にするコマンド。無ければ None。

    主が pdftotext なら pdfminer.six（か pdf2txt.py）、主が pdfminer.six なら Poppler の pdftotext。
    Xpdf の pdftotext は代わりにしない（読めない PDF が同じ化け方をするだけ）。
    pdf2txt.py は PATH を直接見る。pdf_text_command が使う has_pdf2txt と違い、テストの missing の差し替えに引きずられない。
    """
    if primary and primary[0] == "pdftotext":
        if has_pdfminer():
            return _pdfminer_command(pdf, out)
        if os.name != "nt" and shutil.which("pdf2txt.py") is not None:
            return ["pdf2txt.py", "-o", str(out), str(pdf)]
        return None
    if not missing("pdftotext") and is_poppler_pdftotext():
        return _pdftotext_command(pdf, out)
    return None

def _run_pdf_extractor(cmd: list[str], out: Path) -> str:
    """抽出コマンドを動かして .txt を読む。時間切れ・失敗・大きすぎる出力は空文字にして .txt を消す。"""
    done = run_tool(cmd, stderr=subprocess.DEVNULL, cwd=Path(__file__).resolve().parent)
    # 時間切れの書きかけ、途中で失敗した書きかけ、圧縮を解くと何 GB にもなる PDF の文字は使わない。
    # 書きかけを使うと、後半を引用できないのに「原文に無い」と読み違える
    if done is None or done.returncode != 0 or (out.exists() and out.stat().st_size > MAX_BYTES):
        out.unlink(missing_ok=True)
        return ""
    return out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""

def pdf_to_text(pdf: Path) -> str:
    """PDF を、行番号で原文を指せる文字にする。pdftotext なら段組みを保つ -layout を使う。

    主の抽出器の結果が短い・壁か短すぎると判定される・文字化けしているときは、別の抽出器
    （pdftotext ↔ pdfminer.six）でもう一度読み、化けていなくてより良ければそちらに置き換える。
    OCR に回す前にやるのは、文字の層がある PDF を OCR で読み直すより速く、誤りも少ないため。
    """
    out = pdf.with_suffix(".txt")
    # 子の処理は別の作業フォルダで動かすため、ファイルは絶対パスで渡す
    cmd = pdf_text_command(pdf.resolve(), out.resolve())
    if cmd is None:
        return ""
    text = _run_pdf_extractor(cmd, out)
    garbled = is_garbled_pdf_text(text)
    if not garbled and content_problem(text, is_pdf=True)[0] is None:
        return text
    with tempfile.TemporaryDirectory(prefix=".imozuru-pdf-alt-", dir=pdf.parent) as tmp:
        alt_out = Path(tmp).resolve() / "alt.txt"
        alt_cmd = _alternate_pdf_text_command(cmd, pdf.resolve(), alt_out)
        alt = _run_pdf_extractor(alt_cmd, alt_out) if alt_cmd is not None else ""
        if not alt.strip() or is_garbled_pdf_text(alt):
            return text
        if garbled or len(alt.strip()) > len(text.strip()):
            # 置き換えは、読めた別の抽出器の結果が主より良いときだけ。.txt は主の出力のままか、これで上書きする
            shutil.copyfile(alt_out, out)
            return out.read_text(encoding="utf-8", errors="replace")
    return text
_SCRIPT_TABLE = sorted([
    (0x0041, 0x024F, "latin"), (0x0250, 0x02AF, "latin"), (0x1E00, 0x1EFF, "latin"), (0x2C60, 0x2C7F, "latin"),
    (0xA720, 0xA7FF, "latin"), (0xFB00, 0xFB06, "latin"), (0xFF21, 0xFF5A, "latin"),
    (0x0370, 0x03FF, "greek"), (0x1F00, 0x1FFF, "greek"),
    (0x0400, 0x052F, "cyrillic"), (0x1C80, 0x1C8F, "cyrillic"), (0x2DE0, 0x2DFF, "cyrillic"), (0xA640, 0xA69F, "cyrillic"),
    (0x0530, 0x058F, "armenian"), (0x0590, 0x05FF, "hebrew"), (0xFB1D, 0xFB4F, "hebrew"),
    (0x0600, 0x06FF, "arabic"), (0x0750, 0x077F, "arabic"), (0x08A0, 0x08FF, "arabic"),
    (0xFB50, 0xFDFF, "arabic"), (0xFE70, 0xFEFF, "arabic"),
    (0x0900, 0x097F, "devanagari"), (0x0980, 0x09FF, "bengali"), (0x0A00, 0x0A7F, "gurmukhi"),
    (0x0A80, 0x0AFF, "gujarati"), (0x0B00, 0x0B7F, "oriya"), (0x0B80, 0x0BFF, "tamil"),
    (0x0C00, 0x0C7F, "telugu"), (0x0C80, 0x0CFF, "kannada"), (0x0D00, 0x0D7F, "malayalam"),
    (0x0D80, 0x0DFF, "sinhala"), (0x0E00, 0x0E7F, "thai"), (0x0E80, 0x0EFF, "lao"), (0x0F00, 0x0FFF, "tibetan"),
    (0x1000, 0x109F, "myanmar"), (0x10A0, 0x10FF, "georgian"), (0x1780, 0x17FF, "khmer"),
    (0x1100, 0x11FF, "hangul"), (0x3130, 0x318F, "hangul"), (0xA960, 0xA97F, "hangul"),
    (0xAC00, 0xD7FF, "hangul"), (0xFFA0, 0xFFDC, "hangul"),
    # 漢字・ひらがな・カタカナは日本語の文に混ざるため、1つの文字体系として扱う
    (0x3040, 0x30FF, "cjk"), (0x3100, 0x312F, "cjk"), (0x31F0, 0x31FF, "cjk"), (0x3400, 0x4DBF, "cjk"),
    (0x4E00, 0x9FFF, "cjk"), (0xF900, 0xFAFF, "cjk"), (0xFF66, 0xFF9F, "cjk"), (0x20000, 0x2FA1F, "cjk"),
])
_SCRIPT_STARTS = [row[0] for row in _SCRIPT_TABLE]
_COMPATIBLE_SCRIPTS = frozenset({frozenset({"cjk", "hangul"})})
_GARBLE_SAMPLE_CHARS = 50_000
_GARBLE_MIN_CHARS = 80
_GARBLE_RATIO = 0.05
_MOJIBAKE_CHARS = frozenset("縺繝繧ｮ")
_MOJIBAKE_RATIO = 0.20
_MOJIBAKE_MAX_HIRAGANA = 0.02

def _script_of(cp: int) -> str | None:
    """文字（コードポイント）の文字体系の名前。表に無い字は None。"""
    i = bisect.bisect_right(_SCRIPT_STARTS, cp) - 1
    if i >= 0:
        lo, hi, name = _SCRIPT_TABLE[i]
        if lo <= cp <= hi:
            return name
    return None

def _garble_sample(text: str) -> str:
    if len(text) <= _GARBLE_SAMPLE_CHARS * 4:
        return text
    step = len(text) // 4
    return "".join(text[k * step:k * step + _GARBLE_SAMPLE_CHARS] for k in range(4))

@functools.lru_cache(maxsize=8)
def is_garbled_pdf_text(text: str) -> bool:
    """PDF から抽出した本文が文字化けしているか。

    次のどれかに当たると化けとみなす。空白以外が 80 字に満たない文は判断しない。
    (a) 置換文字 U+FFFD・私用領域・制御文字が 5% 以上
    (b) Xpdf の CID フォントの読み違えで出る、複数の文字体系の混在
        - 隣り合う文字が互いに別の非ラテン文字体系（ギリシャ・キリル・アラビア・ヘブライ・インド系など）である境目が 5% 以上
        - 3% 以上を占める非ラテンの文字体系が 3 つ以上
        漢字・かな・カナは1つの体系、ラテンは他との境目を数えない（英語に日本語が混ざるのは普通）
    (c) 直前に基底文字の無い結合記号、または3つ以上続く結合記号が 5% 以上
    (d) Shift-JIS を UTF-8 として読んだ化け（「縺」「繝」と半角カナが 20% 以上で、ひらがなが 2% 未満）
    ふつうの日本語・英語・韓国語・中国語・ロシア語・アラビア語・ギリシャ語・ヘブライ語・ヒンディー語・
    ベトナム語・フランス語・ドイツ語・スペイン語の本文には当たらない
    """
    sample = _garble_sample(text)
    total = broken = transitions = hira = mojibake = marks_bad = 0
    script_counts: dict[str, int] = {}
    prev_script: str | None = None
    run_len = 0
    run_orphan = False
    after_base = False  # 直前（空白をはさまない）に基底文字があるか
    for ch in sample:
        if ch.isspace():
            if run_len and (run_orphan or run_len >= 3):
                marks_bad += run_len
            run_len = 0
            prev_script = None
            after_base = False
            continue
        total += 1
        cat = unicodedata.category(ch)
        if ch == "\ufffd" or cat in ("Co", "Cc"):
            broken += 1
        if cat[0] == "M":
            if run_len == 0:
                run_orphan = not after_base
            run_len += 1
            continue
        if run_len and (run_orphan or run_len >= 3):
            marks_bad += run_len
        run_len = 0
        after_base = True
        cp = ord(ch)
        if 0x3041 <= cp <= 0x309F:
            hira += 1
        if ch in _MOJIBAKE_CHARS or 0xFF71 <= cp <= 0xFF9F:
            mojibake += 1
        if cat[0] != "L":
            prev_script = None
            continue
        script = _script_of(cp)
        if script is not None and script != "latin":
            script_counts[script] = script_counts.get(script, 0) + 1
        if (prev_script is not None and script is not None and script != prev_script
                and "latin" not in (script, prev_script)
                and frozenset({script, prev_script}) not in _COMPATIBLE_SCRIPTS):
            transitions += 1
        prev_script = script
    if run_len and (run_orphan or run_len >= 3):
        marks_bad += run_len
    if total < _GARBLE_MIN_CHARS:
        return False
    if (broken / total >= _GARBLE_RATIO or transitions / total >= _GARBLE_RATIO
            or marks_bad / total >= _GARBLE_RATIO):
        return True
    if sum(1 for n in script_counts.values() if n / total >= 0.03) >= 3:
        return True
    return mojibake / total >= _MOJIBAKE_RATIO and hira / total < _MOJIBAKE_MAX_HIRAGANA

def md_link(text: str, href: str) -> str:
    """原文のリンクを、開いても危険な処理が動かず markdown の形が崩れないように残す。"""
    href = href.strip()
    # JavaScript: や data: のリンクは、.md を開いた先で押すとページの中で動く。http(s) だけ残す。
    # 全角の「＃」などを含む URL は urlsplit が ValueError を出す。リンク1本でページ全体を FAIL にしない
    try:
        scheme = urllib.parse.urlsplit(href).scheme.lower()
    except ValueError:
        return text
    if scheme not in {"http", "https"}:
        return text
    # 括弧と空白が URL の中にあると、[文字](URL) の形がそこで切れる
    href = re.sub(r"[()\s]", lambda m: urllib.parse.quote(m.group(0), safe=""), href)
    # 「\」を先に符号化する。後にすると、元からある「\]」が「\\]」になって「]」が効き直す
    text = text.replace("\\", "\\\\").replace("[", r"\[").replace("]", r"\]")
    return f"[{text}]({href})"

class _TextExtractor(HTMLParser):
    """ax が無い環境で、HTML から本文の文字を取り出す。

    ax ほど本文を見分けられない。<main> か <article> があって中身が十分なら、その中だけを使う。
    無いページではナビゲーションやフッターの文字も混ざるが、行番号で原文を指すには足りる。
    リンクは「後ろへ」たどる手がかりなので `[文字](URL)` で残す。
    """

    FOCUS = {"main", "article"}

    SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}
    BLOCK = {"p", "div", "section", "article", "main", "header", "footer", "nav", "aside",
             "li", "tr", "br", "hr", "pre", "blockquote", "table", "ul", "ol", "dl", "dt", "dd",
             "figure", "figcaption"}
    HEADING = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### ", "h5": "##### ", "h6": "###### "}

    def __init__(self, base: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base = base
        self.parts: list[str] = []
        self.skip = 0
        self.href: str | None = None
        self.link_text: list[str] = []
        self.focus = 0
        self.focus_parts: list[str] = []

    def _emit(self, piece: str) -> None:
        self.parts.append(piece)
        if self.focus:
            self.focus_parts.append(piece)

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif self.skip:
            return
        elif tag in self.FOCUS:
            self.focus += 1
        elif tag in self.HEADING:
            self._emit("\n\n" + self.HEADING[tag])
        elif tag in self.BLOCK:
            self._emit("\n")
        elif tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            if href and not href.startswith("#"):
                try:
                    self.href = urllib.parse.urljoin(self.base, href)
                except ValueError:  # 閉じていない「[」などの壊れた href。リンクにせず文字だけ残す
                    return
                self.link_text = []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            return
        elif tag in self.FOCUS:
            self.focus = max(0, self.focus - 1)
        elif tag in self.HEADING or tag in self.BLOCK:
            self._emit("\n")
        elif tag == "a" and self.href is not None:
            text = " ".join("".join(self.link_text).split())
            self._emit(md_link(text, self.href) if text else "")
            self.href = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.href is not None:
            self.link_text.append(data)
        else:
            self._emit(data)

    def text(self) -> str:
        focused = "".join(self.focus_parts)
        # 中身の薄い <main>（ページの殻だけ）を掴んだときは全体に戻す
        raw = focused if len(focused.strip()) >= MIN_HTML_CHARS else "".join(self.parts)
        lines = (" ".join(line.split()) for line in raw.splitlines())
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"

def valid_source_name(name: str) -> bool:
    """保存する原文の名前は、パスではなく単一のファイル名に限る。

    Windows で使えない字（<>"|?*）は、そこで保存が OSError で止まるので先に断る。
    字の向きを変える制御文字（U+202E など）は、名前の見た目を偽れるので断る。
    「.pages」で終わる名前は、PDF のページ索引（<名前>.pages.json）と同じファイル名になりうるため断る。
    """
    device = name.split(".", 1)[0].rstrip(" ").upper()
    return (bool(name.strip(" .")) and name == name.rstrip(" .")
            and not any(c in name for c in "/\\:<>\"|?*")
            and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in name)
            and not re.search(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", name)
            and not name.lower().endswith(".pages")
            and device not in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
            and not re.fullmatch(r"(?:COM|LPT)[1-9¹²³]", device))
_META_UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]")
UNKNOWN_META = "不明"
_PUBLISHED_FORM = re.compile(r"([0-9]{4})(?:-([0-9]{2})(?:-([0-9]{2}))?)?")

def check_published(value: object) -> str:
    """公開日を YYYY-MM-DD・YYYY-MM・YYYY・「不明」のどれかで返す。英語表記の unknown は「不明」にそろえる。

    YYYY-MM-DD の形のときは、実在する暦日か（2026-02-31 や平年の 02-29 は不可）まで確かめる。
    月までしか無い値は、月が 01-12 の範囲かだけを見る。
    """
    if not isinstance(value, str):
        raise ValueError("published は文字列で指定する")
    if _META_UNSAFE.search(value):
        raise ValueError("published に制御文字・向きを変える字は使えない")
    v = value.strip()
    if v == UNKNOWN_META or v.lower() == "unknown":
        return UNKNOWN_META
    m = _PUBLISHED_FORM.fullmatch(v)
    if not m:
        raise ValueError(f"published は YYYY-MM-DD・YYYY-MM・YYYY・「{UNKNOWN_META}」のどれかにする")
    year, month, day = m.groups()
    if int(year) < 1 or (month is not None and not 1 <= int(month) <= 12) \
            or (day is not None and not 1 <= int(day) <= 31):
        raise ValueError("published の年は 0001 以上、月は 01-12、日は 01-31 にする")
    if day is not None:
        try:
            date(int(year), int(month), int(day))
        except ValueError:
            raise ValueError(f"published の {v} は暦に無い日付") from None
    return v
_DOI_CORE = re.compile(r"10\.\d{4,9}/[^\s?#\"'<>]+")

def normalize_doi(raw: str) -> str:
    """DOI を小文字の標準形（10.xxxx/...）にそろえる。形に合わなければ空文字を返す。"""
    if not raw:
        return ""
    s = urllib.parse.unquote(raw.strip())
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^doi:\s*", "", s, flags=re.I)
    s = s.strip()
    if not _DOI_CORE.fullmatch(s):
        return ""
    return s.lower()

def content_problem(
    text: str,
    *,
    is_pdf: bool,
    short_ok: bool = False,
    html_images: dict | None = None,
) -> tuple[str | None, str | None]:
    """本文が壁・確認画面か短すぎるか文字化けかを判定し、(種別, 理由) を返す。問題なければ (None, None)。

    種別は wall（壁）・image_locked（本文が画像に入っていて文字では取れない）・garbled（PDF の文字化け）・short。
    html_images は inspect_html_images の結果。HTML の本文が短くて、本文に使う画像があるときだけ、
    short ではなく image_locked にする（文字が少ないだけのページと、画像に文字を入れたページを分けるため）。
    """
    floor = 1 if short_ok else (MIN_TEXT_CHARS if is_pdf and not mostly_cjk(text) else MIN_HTML_CHARS)
    head = text[:4000].lower()
    wall = next((p for p in (*WALL_PATTERNS, *CHALLENGE_PATTERNS) if p in head), None)
    if wall and len(text) < MIN_TEXT_CHARS * 4:
        return "wall", f"壁に当たった（{wall}）"
    if is_pdf and not short_ok and is_garbled_pdf_text(text):
        return "garbled", ("PDF の抽出本文が文字化けしている"
                           "（Xpdf の日本語フォント未対応の可能性。poppler または pdfminer.six の導入を推奨）")
    count = (html_images or {}).get("content_image_count", 0)
    if not is_pdf and not short_ok and len(text) < MIN_HTML_CHARS and isinstance(count, int) and count >= 1:
        return "image_locked", f"画像ロック（本文{len(text)}文字・画像{count}件・要ビジョン確認）"
    # ナビ・ヘッダー・フッターのリンクの URL で文字数だけ満たした、中身の無いページ（偽の OK）を落とす。
    # 枠を除いた本文が下限に届かないなら、本文が短いページと同じに扱う
    body_chars = (html_images or {}).get("body_text_chars")
    if (not is_pdf and not short_ok and isinstance(body_chars, int) and body_chars < MIN_HTML_CHARS
            and len(text) >= MIN_HTML_CHARS):
        if isinstance(count, int) and count >= 1:
            return "image_locked", f"画像ロック（枠を除く本文{body_chars}文字・画像{count}件・要ビジョン確認）"
        return "short", f"枠（ナビ・ヘッダー・フッター）を除く本文が短すぎる（{body_chars}文字）"
    if not text.strip() or len(text) < floor:
        return "short", f"本文が短すぎる（{len(text)}文字）"
    return None, None
_TRACKING_PIXEL_MAX = 2
_ICON_MAX = 40
MAX_IMAGE_URLS = 10
MAX_IMAGE_URL_CHARS = 2048
_IMAGE_URL_UNSAFE = re.compile(r"[\x00-\x20\x7f-\x9f\u061c\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff\"'<>\\]")
_CHROME_TAGS = frozenset({"nav", "header", "footer"})
_HIDDEN_TAGS = frozenset({"head", "title", "script", "style", "noscript", "template", "svg"})
_DECORATIVE_IMAGE_HINT = re.compile(r"(?<![a-z])(?:logo|favicon|avatar|emoji|sprite|icon|badge)s?(?![a-z])", re.I)

def _pixel_size(value: str | None) -> int | None:
    """width・height 属性の値（「120」「120px」）を整数にする。「50%」や空は None（大きさを決められない）。"""
    m = re.fullmatch(r"\s*([0-9]{1,5})(?:px)?\s*", value or "", re.I)
    return int(m.group(1)) if m else None

class _ImageInspector(HTMLParser):
    """HTML の中の、本文に使われていそうな画像を数え、枠（nav・header・footer）を除いた本文の文字数も数える。"""

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.counts = {"img": 0, "picture": 0, "canvas": 0, "object": 0}
        self.urls: list[str] = []
        self.body_chars = 0
        self._in_picture = False
        self._picture_has_img = False
        self._picture_in_chrome = False
        self._chrome = 0
        self._hidden = 0

    def _add_url(self, raw: str | None) -> None:
        if not raw or len(self.urls) >= MAX_IMAGE_URLS:
            return
        raw = raw.strip().split()[0] if raw.strip() else ""
        if not raw or len(raw) > MAX_IMAGE_URL_CHARS:
            return
        try:
            url = urllib.parse.urljoin(self.base_url, raw)
        except ValueError:
            return
        # ページが決めた文字列が記録に入る。http(s) だけを通し、制御文字・向きを変える字・空白・引用符は断る。
        # この URL は記録するだけで、取りに行かない
        if (urllib.parse.urlsplit(url).scheme.lower() in ("http", "https") and len(url) <= MAX_IMAGE_URL_CHARS
                and not _IMAGE_URL_UNSAFE.search(url) and url not in self.urls):
            self.urls.append(url)

    @staticmethod
    def _decorative(a: dict) -> bool:
        """class・id・alt・画像のファイル名が、ロゴやアイコンを名乗っているか。"""
        src = (a.get("src") or a.get("data-src") or "").split("?")[0].rsplit("/", 1)[-1]
        return any(_DECORATIVE_IMAGE_HINT.search(v or "") for v in (a.get("class"), a.get("id"), a.get("alt"), src))

    def handle_starttag(self, tag: str, attrs: list) -> None:
        a = {k.lower(): v for k, v in attrs}
        if tag == "body":
            self._hidden = 0  # <head> や <title> の閉じ忘れが本文まで隠さないよう、<body> で戻す
        elif tag == "main":
            self._chrome = 0  # nav などの閉じ忘れが本文まで枠にしないよう、<main> で枠の外へ戻す
        elif tag in _CHROME_TAGS:
            self._chrome += 1
        elif tag in _HIDDEN_TAGS:
            self._hidden += 1
        in_chrome = self._chrome > 0
        if tag == "picture":
            self._in_picture, self._picture_has_img, self._picture_in_chrome = True, False, in_chrome
        elif in_chrome:
            return  # 枠の中の画像は本文の証拠にならない（ヘッダーのロゴ 1 個で、短い記事を画像ロックにしない）
        elif tag == "source" and self._in_picture:
            self._add_url((a.get("srcset") or "").split(",")[0])
        elif tag == "img":
            width, height = _pixel_size(a.get("width")), _pixel_size(a.get("height"))
            tracking = any(n is not None and n <= _TRACKING_PIXEL_MAX for n in (width, height))
            icon = width is not None and height is not None and width < _ICON_MAX and height < _ICON_MAX
            if tracking or icon or self._decorative(a):
                return
            self.counts["img"] += 1
            self._picture_has_img = self._picture_has_img or self._in_picture
            self._add_url(a.get("src") or a.get("data-src") or (a.get("srcset") or "").split(",")[0])
        elif tag == "canvas":
            self.counts["canvas"] += 1
        elif tag == "object" and (a.get("type") or "").lower().startswith("image/"):
            self.counts["object"] += 1
            self._add_url(a.get("data"))

    def handle_endtag(self, tag: str) -> None:
        if tag in _CHROME_TAGS:
            self._chrome = max(0, self._chrome - 1)
        elif tag in _HIDDEN_TAGS:
            self._hidden = max(0, self._hidden - 1)
        elif tag == "picture":
            if self._in_picture and not self._picture_has_img and not self._picture_in_chrome:
                self.counts["picture"] += 1  # img を持たない picture は、source だけが画像
            self._in_picture = False

    def handle_data(self, data: str) -> None:
        if not self._chrome and not self._hidden:
            self.body_chars += sum(1 for c in data if not c.isspace())

def inspect_html_images(html_text: str, base_url: str) -> dict:
    """HTML の本文に使われていそうな画像と、枠を除いた本文の文字数を数える。

    本文の文字が少ないページが、画像に文字を入れたものか見分けるため。
    数えるのは img（追跡用の 1px・40px 未満のアイコン・ロゴなどを名乗る飾りを除く）・picture・canvas・
    type が image/ の object。nav・header・footer の中の画像は数えない。
    戻り値は {"content_image_count": 合計, "counts": 種類別, "image_urls": 最大10件の http(s) の絶対 URL,
    "body_text_chars": nav・header・footer・script・style の外の、空白を除いた文字数}。
    body_text_chars は、ナビのリンクの URL で文字数だけ満たしたページの偽の OK を防ぐのに使う（content_problem）。
    画像の URL は記録に残すだけで、取りに行かない（呼び手が「ビジョンで見る」ときに選ぶ）。
    """
    parser = _ImageInspector(base_url)
    try:
        parser.feed(html_text)
        parser.close()
    except (ValueError, AssertionError, RecursionError):
        pass  # 壊れた HTML でも、そこまでに数えた分は使う
    return {"content_image_count": sum(parser.counts.values()), "counts": dict(parser.counts),
            "image_urls": list(parser.urls), "body_text_chars": parser.body_chars}
