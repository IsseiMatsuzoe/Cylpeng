# Adapted from imozuru, Copyright (c) 2026 MaryCache. MIT; see LICENSE and UPSTREAM.md.
from __future__ import annotations
import contextlib
import errno
import ipaddress
import json
import os
import re
import tempfile
import time
import unicodedata
import urllib.parse
from pathlib import Path
from types import MappingProxyType
from typing import Callable, Iterator
try:  # POSIX。Windows には無く、そのときは msvcrt の範囲ロックへ回す（topic_lock）
    import fcntl
except ImportError:  # pragma: no cover - Windows だけ
    fcntl = None
    import msvcrt
FAKE_IP_NET = ipaddress.ip_network("198.18.0.0/15")
_LDH_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_PORT_TEXT = re.compile(r"(?:\[[^\]]*\]|[^:\[\]]*)(?::[0-9]*)?")
_NUMERIC_LABEL = re.compile(r"[0-9]+|0[xX][0-9a-fA-F]*")
_IPV6_EMBED_NETS = (
    ipaddress.ip_network("::/96"),
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
)

def addresses_inside(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> list:
    """IP と、その IPv6 の中に埋め込まれた IPv4 を返す。

    64:ff9b::7f00:1（NAT64）や ::127.0.0.1 は IPv6 としては「インターネット上」に数えられるが、
    中の IPv4 は 127.0.0.1。NAT64 のある回線では手元へ届く（2026-10-20 の2回目のレビュー）。
    """
    found = [ip]
    if ip.version == 6:
        low32 = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        if ip.ipv4_mapped:
            found.append(ip.ipv4_mapped)
        if ip.sixtofour:
            found.append(ip.sixtofour)
        if ip.teredo:
            found.extend(ip.teredo)
        if any(ip in net for net in _IPV6_EMBED_NETS):
            found.append(low32)
    return found

def ascii_host(host: str) -> str:
    """ホスト名を ASCII にする。ASCII ならそのまま、非 ASCII なら IDNA（Punycode）に直して返す。

    空・制御文字を含む・IDNA に直せない（空のラベルや長すぎるラベル）ときは ValueError。
    直した結果が IP リテラルでなければ、各ラベルが LDH（英数字とハイフン・両端はハイフンでない・63 字まで）かも確認する。
    全角の「％」（NFKC で「%」になる）や NBSP のように、IDNA の変換を通っても ASCII の記号や空白で残る字を、
    ホストとして通さないため。FQDN の末尾の「.」は1個だけ許す。
    標準の idna 符号化（IDNA 2003）を使うのは、外のパッケージを入れず、http.client が
    つなぐときに使う変換と同じ結果にそろえるため。
    """
    if not host or any(ord(c) < 0x20 or ord(c) == 0x7F for c in host):
        raise ValueError("ホスト名が空か、制御文字を含む")
    if host.isascii():
        converted = host
    else:
        try:
            converted = host.encode("idna").decode("ascii")
        except UnicodeError as e:
            raise ValueError(f"ホスト名を IDNA に直せない（{e}）") from e
    try:
        ipaddress.ip_address(converted)
    except ValueError:
        labels = converted.split(".")
        if len(labels) > 1 and labels[-1] == "":
            labels.pop()  # FQDN の末尾の「.」
        if not all(_LDH_LABEL.fullmatch(label) for label in labels):
            raise ValueError("ホスト名のラベルが LDH（英数字とハイフン）でない") from None
    return converted

def ascii_url(url: str) -> str:
    """パスとクエリにそのまま入った日本語の字などを % で符号化し、国際化ドメイン名を Punycode にする。

    urllib は要求の行を ASCII で組むため、辞書の項目名や自治体のファイル名を符号化せずに
    書いたリンクは UnicodeEncodeError で止まる（和竿の漆塗りの試行で 36 本中 2 本）。
    safe に % を入れるため、符号化済みの URL は変わらない。
    ホストが非 ASCII なら、検査と同じ ascii_host の結果に差し替える（ポートは残す）。
    「@」か「%」を含む netloc は検査が断るため、ここでも触らない。
    """
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~")
    query = urllib.parse.quote(p.query, safe="=&%/:+?@!$'()*,;~")
    netloc = p.netloc
    host = p.hostname
    if host and not host.isascii() and "@" not in netloc and "%" not in netloc:
        port = p.port  # 範囲外のポートは ValueError。検査済みの URL では起きない
        netloc = ascii_host(host) + (f":{port}" if port is not None else "")
    return urllib.parse.urlunsplit((p.scheme, netloc, path, query, p.fragment))

def is_ip_literal(host: str) -> bool:
    """ホストが IP アドレスそのものの書き方か。名前を引いた結果ではなく、書かれた形で見る。

    Fake-IP の許可は「名前を引いたら 198.18.0.0/15 に当たった」場合だけに限る。
    宛先を 198.18.0.1 と直接書いた URL まで通すと、手元のサービスへの入口が増えるため。
    IPv4・IPv6（角括弧・末尾の「.」・ゾーン ID の有無を問わない）に加え、inet_aton が数として読む
    省略形（3323068417・0xc6120001・198.18.1・8進）も IP とみなす。
    ラベルがすべて数の形のときだけ true にし、example.com や 0xdeadbeef.com のような実在しうる
    ホスト名は false にする。判断がつかない形は IP とみなす側（止める側）へ倒す。
    """
    h = unicodedata.normalize("NFKC", host).replace("。", ".").replace("｡", ".").strip()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    if h.endswith(".") and not h.endswith(".."):
        h = h[:-1]
    if not h:
        return False
    try:
        ipaddress.ip_address(h.split("%", 1)[0])
        return True
    except ValueError:
        pass
    labels = h.split(".")
    return all(_NUMERIC_LABEL.fullmatch(label) for label in labels)

def is_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """一般のインターネット宛先か。マルチキャスト・未指定・予約済みも拒否する。"""
    return ip.is_global and not (ip.is_multicast or ip.is_unspecified or ip.is_reserved)

def _fake_ip_env() -> bool:
    return False

def _private_env() -> bool:
    return False

def _in_fake_net(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """IPv4 が Fake-IP の帯域か。IPv4-mapped の IPv6 は中の IPv4 を見る。"""
    if ip.version == 6:
        mapped = ip.ipv4_mapped
        return mapped is not None and mapped in FAKE_IP_NET
    return ip in FAKE_IP_NET

def is_blocked_ip(
    ip: ipaddress.IPv4Address | ipaddress.IPv6Address,
    *,
    host_is_literal: bool = False,
    allow_fake_ip: bool | None = None,
) -> bool:
    """この IP へつないではいけないか。

    あるときだけ、名前を引いて 198.18.0.0/15 に当たった IP を通す。ホストが IP リテラルなら許可しない。
    """
    if is_public_ip(ip):
        return False
    if allow_fake_ip is None:
        allow_fake_ip = _fake_ip_env()
    if allow_fake_ip and not host_is_literal and _in_fake_net(ip):
        return False
    return True

def check_resolved_ips(
    host: str,
    addrs: list[str],
    *,
    allow_private: bool | None = None,
    allow_fake_ip: bool | None = None,
) -> tuple[ipaddress.IPv4Address | ipaddress.IPv6Address, bool] | None:
    """名前を引いた先の全部を検査する。止めるべき IP があれば (その IP, Fake-IP の許可で通せる形か) を返す。

    1つでも止める IP があれば全体を止める。[198.18.0.1, 127.0.0.1] のように Fake-IP と手元の宛先が
    混ざる答えを、Fake-IP の許可だけで通さないため。IPv6 に埋め込まれた IPv4 も全部見る。
    戻り値の2つ目は、止めた IP が Fake-IP の帯域で、かつホストが IP リテラルでないこと。
    """
    if allow_private is None:
        allow_private = _private_env()
    if allow_private:
        return None
    literal = is_ip_literal(host)
    for addr in addrs:
        for ip in addresses_inside(ipaddress.ip_address(addr.split("%", 1)[0])):  # IPv6 の %eth0 を外す
            if is_blocked_ip(ip, host_is_literal=literal, allow_fake_ip=allow_fake_ip):
                return ip, (not literal and _in_fake_net(ip))
    return None

def check_url_safety(url: str, *, resolver: Callable[[str], list[str]]) -> str | None:
    """取りに行ってはいけない URL なら理由を、よければ None を返す。

    URL も転送の先も、検索結果のページを書いた他人が決める。127.0.0.1 や社内の宛先を書かれると、
    手元で動いているサービス（開発用のサーバー・ローカルの AI・ブラウザのデバッグ口）の中身を
    sources/ に写してしまう（2026-10-20 のレビュー）。名前を引いた先が全部インターネット上の
    宛先のときだけ通す。10進や16進で書いた IP も、名前を引けば 127.0.0.1 などになるため同じく止まる。
    名前を引いてから接続するまでの間に引き先を変える手（DNS rebinding）は、つなぐ直前に
    引き直して確認した IP へじかにつなぐこと（呼び手の _pinned_connection）で防ぐ。
    プロキシを通すときは名前をプロキシが引くため、この固定では DNS rebinding を防げない。

    ホストの部分に「@」か「%」があれば断る。urlsplit は「x@a.example」の a.example を見るが、
    urllib は x@a.example をそのまま引き、「%61」は urllib だけが a に戻す。検査とつなぐ先がずれる。
    宛先の検査だけを外せる（http(s) の検査は残る）。Fake-IP の環境では、名前を引いた先が
    resolver は名前を引く関数で、テストが差し替えられるよう呼び手から受け取る。
    """
    # urlsplit は \t・\r・\n を黙って外し、NUL は resolver やソケットへ渡る。検査と接続の見る URL がずれるため、
    # 制御文字（NUL・改行・タブなど）を含む URL は構文を読む前に断る
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in url):
        return "URL の形が壊れている"
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname
        # 範囲外（:99999）や数字でないポート（:abc・全角の :８０）は、ここで ValueError にして断る。
        # 全角の数字は古い Python の int() が通すため、ASCII の数字だけかも自分で見る
        if p.port is not None and p.port > 65535:
            raise ValueError("ポートが範囲外")
        if not _PORT_TEXT.fullmatch(p.netloc.rpartition("@")[2]):
            raise ValueError("ポートが ASCII の数字でない")
    except ValueError:
        return "URL の形が壊れている"
    if p.scheme.lower() not in {"http", "https"}:
        return "http(s) の URL だけを取りに行く"
    if not host:
        return "URL にホストが無い"
    if "@" in p.netloc or "%" in p.netloc:
        return "URL のホストに「@」か「%」が入っている"
    # 国際化ドメイン名は、検査より前に Punycode（ASCII）へ1回だけ直す。検査も接続（ascii_url）も
    # この直した名前を使うため、検査した宛先とつなぐ宛先がずれない。全角の「。」や全角の数字で
    # 書いた 127.0.0.1 も、直せば普通の 127.0.0.1 になって下の検査で止まる。
    # ASCII のホストも同じ関数で LDH を確認する（空白や制御文字を含む名前を resolver に渡さない）
    try:
        host = ascii_host(host)
    except ValueError:
        return "URL の形が壊れている"
    if _private_env():
        return None
    try:
        addrs = resolver(host)
    except (OSError, UnicodeError, ValueError) as e:
        return f"ホストを引けない（{e}）"
    hit = check_resolved_ips(host, addrs, allow_private=False)
    if hit is None:
        return None
    return "Non-public destination rejected"

UNKNOWN_ORIGIN = "不明"
_ORIGIN_UNSAFE = re.compile(
    "[\x00-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff\ud800-\udfff]")
_URL_FORBIDDEN = re.compile(r"[\s\"'<>\\]")
_SCHEME_HEAD = re.compile(r"([A-Za-z][A-Za-z0-9+.\-]*):(.*)", re.S)
_DANGEROUS_SCHEMES = frozenset({
    "javascript", "data", "vbscript", "file", "blob", "about", "ftp", "mailto", "tel", "sms", "intent", "view-source",
})
_TRACKING_PARAM = re.compile(r"(?:utm_.*|fbclid|gclid|mc_cid|mc_eid|ref_src)", re.I)
_ARXIV_NEW = r"[0-9]{4}\.[0-9]{4,5}"
_ARXIV_OLD = r"[A-Za-z]+(?:-[A-Za-z]+)*(?:\.[A-Za-z]+(?:-[A-Za-z]+)*)?/[0-9]{7}"
_ARXIV_ID = re.compile(rf"({_ARXIV_NEW}|{_ARXIV_OLD})(?:v[0-9]+)?")
_ARXIV_PATH = re.compile(rf"/(?:abs|html|pdf)/({_ARXIV_NEW}|{_ARXIV_OLD})(?:v[0-9]+)?(?:\.pdf)?")
_ARXIV_HOSTS = frozenset({"arxiv.org", "export.arxiv.org", "ar5iv.org", "ar5iv.labs.arxiv.org"})
_DOI_BODY = re.compile(r"10\.[0-9]{4,9}/[^\s\"'<>\\]+")
_DOI_HOSTS = frozenset({"doi.org", "dx.doi.org"})
_ARXIV_DOI_PREFIX = "10.48550/arxiv."
_PERCENT_RUN = re.compile(r"(?:%[0-9A-Fa-f]{2})+")
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")

def _canon_percent(text: str) -> str:
    """`%XX` の書き方をそろえる。同じパスの別の書き方（%e3%81%82・%E3%81%82・あ）を同じ文字列にするため。

    UTF-8 として読める非 ASCII の字と、予約されていない ASCII（英数字と -._~）は字に戻し、
    それ以外の `%XX` は 16 進を大文字にして残す。「%2F」を「/」に戻さないのは、パスの区切りに
    変わると別のページを指すため。読めないバイト列と、制御文字・向きを変える字・空白になる字は
    `%XX` のまま残し、origin に入れない字（_ORIGIN_UNSAFE）が復号で紛れ込まないようにする。
    """
    def decode(match: re.Match[str]) -> str:
        raw = bytes.fromhex(match.group(0).replace("%", ""))
        out: list[str] = []
        for ch in raw.decode("utf-8", errors="surrogateescape"):
            code = ord(ch)
            if 0xDC80 <= code <= 0xDCFF:  # surrogateescape が、不正なバイトの代わりに入れた字の範囲
                out.append(f"%{code - 0xDC00:02X}")
            elif ch in _UNRESERVED:
                out.append(ch)
            elif code >= 0x80 and unicodedata.category(ch)[0] in "LNMSP" and not _ORIGIN_UNSAFE.match(ch):
                out.append(ch)
            else:
                out.extend(f"%{b:02X}" for b in ch.encode("utf-8"))
        return "".join(out)

    return unicodedata.normalize("NFC", _PERCENT_RUN.sub(decode, text))

def _arxiv_key(raw: str) -> str:
    """arXiv の ID から版（v2）を外し、小文字の `arxiv:<id>` にする。版違いを同じ出典として数えるため。"""
    m = _ARXIV_ID.fullmatch(raw)
    if m is None:
        raise ValueError("arXiv の ID の形ではない")
    return f"arxiv:{m.group(1).lower()}"

def doi_key(ident: str) -> str:
    """DOI を比べるための鍵にする。`doi:10.xxxx/yyy`（小文字・末尾の記号を保持）を返す。

    arXiv が自分の論文に振る DOI（10.48550/arxiv.<ID>）は、同じ論文の arXiv URL と同じ出典のため
    `arxiv:<ID>` にそろえる。空白・引用符・山括弧・制御文字を含む値や、DOI の形でない値は ValueError。
    """
    if not isinstance(ident, str):
        raise ValueError("DOI は文字列で指定する")
    s = ident.strip()
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^doi:", "", s, flags=re.I)
    if _ORIGIN_UNSAFE.search(s) or _URL_FORBIDDEN.search(s):
        raise ValueError("DOI に空白・引用符・山括弧・制御文字は使えない")
    s = _canon_percent(s).lower()
    if not _DOI_BODY.fullmatch(s):
        raise ValueError("DOI の形ではない")
    if s.startswith(_ARXIV_DOI_PREFIX):
        return _arxiv_key(s[len(_ARXIV_DOI_PREFIX):])
    return f"doi:{s}"

def _normalize_http_origin(value: str) -> str:
    """http(s) の URL を、同じページを指す別の書き方が同じ文字列になる形にする。"""
    if _URL_FORBIDDEN.search(value):
        raise ValueError("origin の URL に空白・引用符・山括弧・バックスラッシュは使えない")
    try:
        parts = urllib.parse.urlsplit(value)
        port = parts.port  # 範囲外のポートは、読んだ時点で ValueError になる
    except ValueError as e:
        raise ValueError(f"origin の URL を読めない（{e}）") from None
    # 空の「@」（http://@host/）も資格情報の入口のため断る
    if "@" in parts.netloc:
        raise ValueError("origin の URL に資格情報を含めない")
    if not parts.hostname:
        raise ValueError("origin にホストのある http(s) の URL を指定する")
    if port == 0:
        raise ValueError("origin の URL のポートが 0")
    scheme = parts.scheme.lower()
    host = parts.hostname.lower().rstrip(".")
    for prefix in ("www.", "m."):
        # 残りにドットが無い（www.com・m.jp）ときは、ホスト名そのもののため外さない
        if host.startswith(prefix) and "." in host[len(prefix):]:
            host = host[len(prefix):]
    path = urllib.parse.unquote(parts.path) if host in _DOI_HOSTS else _canon_percent(parts.path)
    if host in _DOI_HOSTS:
        try:
            return doi_key(path.lstrip("/"))
        except ValueError:
            pass  # DOI の形でなければ普通の URL として残す
    elif host in _ARXIV_HOSTS:
        m = _ARXIV_PATH.fullmatch(path.rstrip("/"))
        if m:
            return _arxiv_key(m.group(1))
    if ":" in host:
        host = f"[{host}]"
    default = 80 if scheme == "http" else 443
    netloc = host if port is None or port == default else f"{host}:{port}"
    kept = [_canon_percent(q) for q in parts.query.split("&")
            if q and not _TRACKING_PARAM.fullmatch(urllib.parse.unquote_plus(q.partition("=")[0]))]
    # 並びだけが違う同じ問い合わせを同じ鍵にする。同じ名前の複数指定（a=2&a=1）は、並びに意味があるため入れ替えない
    kept.sort(key=lambda q: q.partition("=")[0])
    return urllib.parse.urlunsplit((scheme, netloc, path.rstrip("/"), "&".join(kept), ""))

def normalize_origin(value: object) -> str:
    """一次出典の値を、同じ出典なら同じ文字列になる形にそろえる。

    - None・空・「不明」・unknown は「不明」
    - 文字列でない値と、制御文字・向きを変える字・サロゲートを含む値は ValueError
    - arXiv（arxiv: 表記・arxiv.org・ar5iv の abs/html/pdf）は `arxiv:<ID>`（版と .pdf は外す）
    - DOI（doi: 表記・doi.org・arXiv の DOI）は `doi:<DOI>`（arXiv の DOI は `arxiv:<ID>`）
    - http(s) の URL は、ホストの小文字化・www.／m. の除去・既定ポートの除去・追跡用パラメータと
      フラグメントと末尾の「/」の除去。資格情報・ポート 0・空白や引用符・http(s) 以外の危ない書き方は ValueError
    - それ以外は URL でない自由文として、空白をそろえて casefold する（「Data: 総務省統計局 2023」など）
    """
    if value is None:
        return UNKNOWN_ORIGIN
    if not isinstance(value, str):
        raise ValueError("origin は文字列で指定する")
    if _ORIGIN_UNSAFE.search(value):
        raise ValueError("origin に制御文字・向きを変える字は使えない")
    v = unicodedata.normalize("NFC", value).strip()
    if not v or v == UNKNOWN_ORIGIN or v.lower() == "unknown":
        return UNKNOWN_ORIGIN
    head = _SCHEME_HEAD.fullmatch(v)
    if head is not None:
        scheme, rest = head.group(1).lower(), head.group(2)
        if scheme == "arxiv":
            return _arxiv_key(rest.strip())
        if scheme == "doi":
            return doi_key(rest)
        if rest.startswith("//"):
            if scheme not in ("http", "https"):
                raise ValueError(f"origin の {scheme}:// は使えない（http(s) の URL か出典の名前にする）")
            return _normalize_http_origin(v)
        if scheme in _DANGEROUS_SCHEMES and not rest[:1].isspace():
            raise ValueError(f"origin に {scheme}: の書き方は使えない")
    return " ".join(v.split()).casefold()

def _substantive(ch: str) -> bool:
    """文字か数字か（Unicode の一般カテゴリが L か N）。記号・区切り・空白は実質の字に数えない。"""
    return unicodedata.category(ch)[0] in "LN"
_INVISIBLE_EXTRA = frozenset("\u00ad\u034f") | frozenset(chr(c) for c in range(0xFE00, 0xFE10))
_WRITE_MODE = 0o644

def fsync_dir(path: Path) -> None:
    """ディレクトリの変更（改名・新規作成）を、できる範囲でディスクへ書き切る。

    ディレクトリを開けない環境（Windows）や fsync を断る環境では、何もせず戻る。
    ファイル本体の fsync は呼び手が済ませている。ここが失敗しても書き込み自体は成功として扱う。
    """
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(path, flags)
    except (OSError, AttributeError):
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)

def atomic_write_bytes(path: Path, data: bytes) -> None:
    """同じフォルダの一時ファイルへ書き、fsync してから os.replace で置き換える。

    途中で落ちても、読み手は更新前の完全な内容か更新後の完全な内容のどちらかだけを見る。
    書き込みに失敗したら一時ファイルを消す。置き換え先が symlink なら、リンクの先を
    書き換えてしまうため断る（OSError）。
    """
    if path.is_symlink():
        raise OSError(f"symlink には書かない: {path.name}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, _WRITE_MODE)  # mkstemp は 0600 で作るため、他の原文と同じ権限に直す
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    fsync_dir(path.parent)

def atomic_write_text(path: Path, text: str, *, newline: str = "\n") -> None:
    """UTF-8 の文字列を atomic_write_bytes で書く。newline は文中の改行を置き換える先。"""
    if newline != "\n":
        text = text.replace("\n", newline)
    atomic_write_bytes(path, text.encode("utf-8"))
LOCK_TIMEOUT_SECONDS = 60.0
_LOCK_POLL_SECONDS = 0.05
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)  # Windows には無い。symlink の拒否は事前の lstat で補う

def _open_nofollow(path: Path, flags: int) -> int:
    """symlink を辿らずに開く。POSIX は O_NOFOLLOW（検査と開く間の差し替えも防ぐ）、Windows は事前に lstat で断る。"""
    if not _O_NOFOLLOW and path.is_symlink():
        raise OSError(f"symlink には書かない: {path.name}")
    try:
        return os.open(path, flags | _O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0), _WRITE_MODE)
    except OSError as e:
        if _O_NOFOLLOW and e.errno in (getattr(errno, "ELOOP", -1), getattr(errno, "EMLINK", -1)):
            raise OSError(f"symlink には書かない: {path.name}") from e
        raise

@contextlib.contextmanager
def topic_lock(lock_path: Path | str, *, timeout: float = LOCK_TIMEOUT_SECONDS) -> Iterator[None]:
    """専用のロックファイルの排他ロック（POSIX は flock(LOCK_EX)、Windows は msvcrt の 1 バイト）を持つ間だけ yield する。

    同じ調べもの（topic）のフォルダへ、複数のプロセスが同時に読み・追記・置き換えをしても、
    「読んで確認してから追記する」までを 1 つの塊にするために使う。ロックは、守る対象のファイル自身ではなく
    専用のファイルに掛ける（atomic_write の置き換えで、掛けた先の inode が入れ替わるため）。
    ロックファイルは symlink なら断り（OSError）、無ければ作る。内容は読み書きしない。
    プロセスが落ちると OS がロックを外す。timeout 秒待っても取れなければ TimeoutError。
    ロックの範囲は 1 つのファイル記述子で、同じプロセスの中でも、開き直した 2 つ目は待つ（入れ子にしない）。
    """
    fd = _open_nofollow(Path(lock_path), os.O_RDWR | os.O_CREAT)
    try:
        _acquire(fd, timeout)
        try:
            yield
        finally:
            _release(fd)
    finally:
        os.close(fd)

def _acquire(fd: int, timeout: float) -> None:
    if fcntl is not None:
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("ロックを取れない（別のプロセスが掴んだまま）") from None
                time.sleep(_LOCK_POLL_SECONDS)
    deadline = time.monotonic() + timeout  # pragma: no cover - Windows だけ
    while True:  # pragma: no cover
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            if time.monotonic() >= deadline:
                raise TimeoutError("ロックを取れない（別のプロセスが掴んだまま）") from None
            time.sleep(_LOCK_POLL_SECONDS)

def _release(fd: int) -> None:
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_UN)
        else:  # pragma: no cover - Windows だけ
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass  # fd を閉じれば OS がロックを外す

def locked_append_jsonl(path: Path | str, record: object, *, lock_path: Path | str | None = None) -> None:
    """JSONL（1 行 1 件）へ、ロックを持ったまま 1 件を追記する。locked_append_jsonl_batch の 1 件版。"""
    locked_append_jsonl_batch(path, [record], lock_path=lock_path)

def locked_append_jsonl_batch(path: Path | str, records: list, *, lock_path: Path | str | None = None) -> None:
    """JSONL（1 行 1 件）へ、1 つのロックの下で records を順に追記する。

    lock_path の既定は同じフォルダの「.<名前>.lock」。path が symlink なら O_NOFOLLOW で断る（OSError）。
    末尾が改行で終わっていない（前の書き込みが途中で落ちた）ときは、先に改行を入れて、新しい行を
    壊れた行へ連結しない。全件を 1 回の write にまとめて書き、fsync まで済ませてから戻る。
    NaN・Infinity は JSON に無いため ValueError（1 件も書かない）。書けなかった OSError は呼び手へ返す
    （黙って捨てず、どう扱うかは呼び手が決める）。
    """
    path = Path(path)
    body = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in records).encode("utf-8")
    if not body:
        return
    lock = Path(lock_path) if lock_path is not None else path.with_name(f".{path.name}.lock")
    with topic_lock(lock):
        fd = _open_nofollow(path, os.O_RDWR | os.O_APPEND | os.O_CREAT)
        try:
            size = os.fstat(fd).st_size
            prefix = b""
            if size:
                os.lseek(fd, size - 1, os.SEEK_SET)
                if os.read(fd, 1) != b"\n":
                    prefix = b"\n"
            view = memoryview(prefix + body)
            while view:
                view = view[os.write(fd, view):]  # O_APPEND のため、位置に関わらず末尾へ書く
            os.fsync(fd)
        finally:
            os.close(fd)

def normalize_url_key(url: str, *, strict: bool = False) -> str:
    """URL を、同じ出典なら同じ文字列になる照合用の鍵にする。normalize_origin に任せる。

    http と https は同じ鍵にそろえる（「https://」で返す）。www.／m.・既定ポート・末尾の「/」・
    フラグメント・追跡用パラメータ・arXiv の abs／pdf／バージョン・DOI の URL は normalize_origin が畳む。
    strict=False（表示や照合の呼び手向け）は、読めない値でも落とさず、前後の空白を外した文字列を返す。
    空・不明は空文字列（鍵なし）。strict=True は、読めない値・http(s)／DOI／arXiv 以外の値を ValueError にする。
    """
    try:
        key = normalize_origin(url)
    except ValueError:
        if strict:
            raise
        return url.strip() if isinstance(url, str) else ""
    if key == UNKNOWN_ORIGIN:
        if strict:
            raise ValueError("URL が空か不明")
        return ""
    if key.startswith("http://"):
        key = "https://" + key[len("http://"):]
    if strict and not key.startswith(("https://", "doi:", "arxiv:")):
        raise ValueError("http(s) の URL・DOI・arXiv のどれでもない")
    return key
SECRET_QUERY_KEYS: frozenset[str] = frozenset({
    "api_key",
    "apikey",
    "appid",
    "token",
    "insttoken",
    "access_token",
    "key",
})
PRIVACY_QUERY_KEYS: frozenset[str] = frozenset({
    "mailto",
    "email",
})
_USERINFO_RE = re.compile(r"(://)[^/?#\s]+@")
_FALLBACK_QUERY_PARAM_RE = re.compile(r"(?:^|(?<=[?&\s]))([^=&#?\s/]+)=([^&#\s]*)")
_DOI_PUBLISHER_PREFIXES: MappingProxyType[str, str] = MappingProxyType({
    "10.1007/": "springer_nature",
    "10.1038/": "springer_nature",
    "10.1186/": "springer_nature",
    "10.1057/": "springer_nature",
    "10.1016/": "elsevier",
    "10.1053/": "elsevier",
    "10.1067/": "elsevier",
    "10.1078/": "elsevier",
    "10.1002/": "wiley",
    "10.1111/": "wiley",
    "10.1046/": "wiley",
    "10.1093/": "oup",
    "10.2307/": "jstor",
    "10.1126/": "aaas",
})
_HOST_PUBLISHER_MAP: MappingProxyType[str, str] = MappingProxyType({
    "link.springer.com": "springer_nature",
    "www.nature.com": "springer_nature",
    "nature.com": "springer_nature",
    "api.springernature.com": "springer_nature",
    "biomedcentral.com": "springer_nature",
    "springeropen.com": "springer_nature",
    "www.sciencedirect.com": "elsevier",
    "sciencedirect.com": "elsevier",
    "api.elsevier.com": "elsevier",
    "www.cell.com": "elsevier",
    "cell.com": "elsevier",
    "www.thelancet.com": "elsevier",
    "thelancet.com": "elsevier",
    "onlinelibrary.wiley.com": "wiley",
    "api.wiley.com": "wiley",
    "academic.oup.com": "oup",
    "www.jstor.org": "jstor",
    "jstor.org": "jstor",
    "www.science.org": "aaas",
    "science.org": "aaas",
    "www.jstage.jst.go.jp": "jstage",
    "jstage.jst.go.jp": "jstage",
    "api.jstage.jst.go.jp": "jstage",
    "arxiv.org": "arxiv",
    "export.arxiv.org": "arxiv",
})
PIRATE_HOST_LABELS: frozenset[str] = frozenset({
    "sci-hub",
    "scihub",
    "libgen",
    "annas-archive",
    "z-library",
    "z-lib",
    "1lib",
    "booksc",
    "b-ok",
    "zlibrary",
    "singlelogin",
})
_PIRATE_NUMBERED_LABEL_RE = re.compile(
    r"^(?:" + "|".join(re.escape(lbl) for lbl in sorted(PIRATE_HOST_LABELS, key=len, reverse=True)) + r")[0-9]+$"
)
PIRATE_DOMAIN_SUFFIXES: frozenset[str] = frozenset({
    "sci-hub.se",
    "sci-hub.st",
    "sci-hub.ru",
    "scihub.ru",
    "libgen.rs",
    "libgen.is",
    "libgen.st",
    "libgen.li",
    "library.lol",
    "annas-archive.org",
    "annas-archive.se",
    "annas-archive.li",
    "z-lib.org",
    "z-library.sk",
    "z-library.se",
    "1lib.sk",
    "booksc.org",
    "b-ok.cc",
    "zlibrary.to",
    "singlelogin.re",
    "singlelogin.se",
})
_PROXY_ACADEMIC_LABELS: frozenset[str] = frozenset({
    "lib",
    "library",
    "univ",
    "university",
    "college",
    "campus",
    "scholar",
})
_IDP_LABEL_RE = re.compile(r"^idp(?:-[a-z0-9-]+|[0-9]+)?$")
_PROXY_PREFIX_LABEL_RE = re.compile(r"^(?:proxy[0-9]*|proxy-[a-z0-9-]+|[a-z0-9-]+-proxy)$")

def _redact_query_string(query: str, *, redact_keys: frozenset[str] = SECRET_QUERY_KEYS) -> str:
    """非秘密パラメータの順序とエンコード表記を保つため、parse_qsl/urlencode を使わず & 区切りで処理する。"""
    if not query:
        return query
    redacted: list[str] = []
    for item in query.split("&"):
        raw_key, sep, _ = item.partition("=")
        if sep and urllib.parse.unquote(raw_key).lower() in redact_keys:
            redacted.append(f"{raw_key}=[REDACTED]")
        else:
            redacted.append(item)
    return "&".join(redacted)

def _redact_fallback_params(text: str, *, redact_keys: frozenset[str] = SECRET_QUERY_KEYS) -> str:
    """urlsplit が失敗した文字列や裸のクエリ形式文字列から秘密情報だけを伏せる。"""
    def replace(match: re.Match[str]) -> str:
        raw_key = match.group(1)
        if urllib.parse.unquote(raw_key).lower() in redact_keys:
            return f"{raw_key}=[REDACTED]"
        return match.group(0)

    return _FALLBACK_QUERY_PARAM_RE.sub(replace, _USERINFO_RE.sub(r"\1", text))

def redact_secret_url(url: str, *, include_privacy: bool = False) -> str:
    """URL 内の秘密クエリパラメータ値を [REDACTED] に置換し、authority の userinfo を除去する。

    API キー等を保持した URL をログ・台帳・エラーメッセージに安全に出力するために使う。
    include_privacy=True の場合は mailto/email 等の連絡先クエリも伏せる。
    空文字や不正な URL が渡されても例外で落とさず、可能な範囲でマスクした文字列を返す。
    """
    if not isinstance(url, str) or not url:
        return ""
    redact_keys = (SECRET_QUERY_KEYS | PRIVACY_QUERY_KEYS) if include_privacy else SECRET_QUERY_KEYS
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return _redact_fallback_params(url, redact_keys=redact_keys)

    netloc = parts.netloc
    if "@" in netloc:
        netloc = netloc.rpartition("@")[2]

    if parts.query:
        query = _redact_query_string(parts.query, redact_keys=redact_keys)
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, query, parts.fragment))

    if "?" in url or parts.scheme or netloc:
        if netloc != parts.netloc:
            return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, "", parts.fragment))
        return url

    # スキーム・authority・? が無い裸のクエリ形式（例: "api_key=secret&q=1"）を補う
    return _redact_fallback_params(url, redact_keys=redact_keys)

def redact_logged_url(url: str) -> str:
    """ログ・台帳・公開成果物へ残す URL から秘密鍵とプライバシーパラメータ（mailto/email）を伏せる。"""
    return redact_secret_url(url, include_privacy=True)

def _iter_domain_suffixes(host: str) -> Iterator[str]:
    """evil-nature.com 等の部分一致誤認を避けるため、ラベル境界ごとの接尾辞を長い順に返す。"""
    candidate = host
    while candidate:
        yield candidate
        _, dot, candidate = candidate.partition(".")
        if not dot:
            break

def publisher_hint(doi: str | None, url: str | None = None) -> str | None:
    """正規化 DOI プレフィックスと URL ホスト名から出版社識別子を返す純関数。

    DOI で一意に決まらない場合は URL のホスト名（小文字化・末尾ドット除去）で補う。
    該当しない場合や不正入力は None を返す。
    """
    if isinstance(doi, str):
        stripped_doi = doi.strip()
        if stripped_doi:
            if (
                stripped_doi.lower().startswith("arxiv:")
                and len(stripped_doi) > 6
                and not _ORIGIN_UNSAFE.search(stripped_doi)
                and not _URL_FORBIDDEN.search(stripped_doi)
            ):
                return "arxiv"
            try:
                key = doi_key(stripped_doi)
            except ValueError:
                key = ""
            if key.startswith("arxiv:"):
                return "arxiv"
            if key.startswith("doi:"):
                prefix = key[4:].partition("/")[0] + "/"
                pub = _DOI_PUBLISHER_PREFIXES.get(prefix)
                if pub is not None:
                    return pub

    if isinstance(url, str):
        stripped_url = url.strip()
        if stripped_url and not _ORIGIN_UNSAFE.search(stripped_url):
            try:
                parts = urllib.parse.urlsplit(stripped_url)
                host = parts.hostname
            except ValueError:
                return None
            if host and parts.scheme.lower() in {"http", "https", ""}:
                normalized_host = host.lower().rstrip(".")
                for suffix in _iter_domain_suffixes(normalized_host):
                    pub = _HOST_PUBLISHER_MAP.get(suffix)
                    if pub is not None:
                        return pub
    return None

def _extract_candidate_host(url_or_host: str) -> str | None:
    """URL またはホスト名単体から ASCII・小文字・末尾ドット除去済みのホスト名を抽出する。"""
    if not isinstance(url_or_host, str):
        return None
    s = url_or_host.strip()
    if not s or any(ord(c) < 0x20 or ord(c) == 0x7F for c in s):
        return None
    if "://" not in s and not s.startswith("//"):
        head = _SCHEME_HEAD.fullmatch(s)
        if head is not None and head.group(1).lower() in _DANGEROUS_SCHEMES:
            return None
        candidate = f"//{s}"
    else:
        candidate = s
    try:
        parts = urllib.parse.urlsplit(candidate)
        host = parts.hostname
        if parts.port is not None and parts.port > 65535:
            return None
        if not _PORT_TEXT.fullmatch(parts.netloc.rpartition("@")[2]):
            return None
    except ValueError:
        return None
    if not host:
        return None
    try:
        ascii_name = ascii_host(host)
    except ValueError:
        return None
    return ascii_name.lower().rstrip(".")

def is_pirate_host(url_or_host: str) -> bool:
    """海賊版・シャドウライブラリ系ドメインかをラベル境界で判定する純関数。

    URL とホスト名単体の双方を受け付け、空文字・不正文字列・IP リテラルは False を返す。
    """
    host = _extract_candidate_host(url_or_host)
    if not host:
        return False
    # IP アドレス直接指定はシャドウライブラリのドメイン判定対象外とする
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    labels = host.split(".")
    if len(labels) < 2:
        return False
    if any(
        label in PIRATE_HOST_LABELS or _PIRATE_NUMBERED_LABEL_RE.fullmatch(label) is not None
        for label in labels[:-1]
    ):
        return True
    return any(suffix in PIRATE_DOMAIN_SUFFIXES for suffix in _iter_domain_suffixes(host))

def _is_academic_proxy_domain(labels: list[str]) -> bool:
    if labels[-1] == "edu":
        return True
    if len(labels) >= 3 and labels[-2] in ("ac", "edu") and len(labels[-1]) == 2:
        return True
    return any(lbl in _PROXY_ACADEMIC_LABELS for lbl in labels[:-1])

def is_proxy_host(url_or_host: str) -> bool:
    """機関プロキシ・認証基盤（EZproxy・OpenAthens・Shibboleth/学認等）のホストかを判定する純関数。

    公開成果物への所属機関ドメイン漏洩を防ぐために使う。正当な出版社ホストは False を返す。
    """
    host = _extract_candidate_host(url_or_host)
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    labels = host.split(".")
    if len(labels) < 2:
        return False
    if any(suffix in ("openathens.net", "idm.oclc.org") for suffix in _iter_domain_suffixes(host)):
        return True
    sub_labels = labels[:-1]
    for label in sub_labels:
        if (
            label in ("ezproxy", "ezp", "openathens", "shibboleth", "gakunin", "libproxy")
            or label.startswith(("ezproxy", "ezp-", "libproxy", "openathens-", "shibboleth-", "gakunin-"))
            or label.endswith(("-ezproxy", "-ezp", "-libproxy", "-openathens", "-shibboleth", "-gakunin"))
            or re.fullmatch(r"ezp[0-9]+(?:-[a-z0-9-]+)?|[a-z0-9-]+-ezp[0-9]+", label) is not None
            or _IDP_LABEL_RE.fullmatch(label) is not None
        ):
            return True
    if any(_PROXY_PREFIX_LABEL_RE.fullmatch(label) is not None for label in sub_labels):
        return _is_academic_proxy_domain(labels)
    return False
