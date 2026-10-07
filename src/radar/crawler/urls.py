"""
URL 처리 유틸리티

붙임4 비교 규칙: 끝의 '/' 유무, http/https 차이, '#' 이하는 무시.
쿼리 값이 다르면 다른 페이지, 쿼리 순서만 다르면 같은 페이지.
"""
import re
from urllib.parse import parse_qsl, urldefrag, urlencode, urlparse

SKIP_EXT = (
    ".pdf", ".hwp", ".hwpx", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".rar",
    ".7z", ".alz", ".egg", ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico",
    ".mp3", ".mp4", ".avi", ".wmv", ".mov", ".exe", ".msi", ".txt", ".csv", ".xml", ".json",
    ".js", ".css",
)
SKIP_PATTERN = re.compile(r"(logout|logoff|signout|filedown|download|atchfile|fileid=)", re.I)


def ensure_scheme(url: str) -> str:
    url = url.strip()
    if re.match(r"^(https?|file)://", url, re.I):
        return url
    return "https://" + url


def strip_fragment(url: str) -> str:
    return urldefrag(url)[0]


def _netloc(p, strip_www: bool) -> str:
    host = (p.hostname or "").lower()
    if strip_www and host.startswith("www."):
        host = host[4:]
    default = {"http": 80, "https": 443}.get(p.scheme)
    try:
        port = p.port
    except ValueError:
        port = None
    return host if (port is None or port == default) else f"{host}:{port}"


def url_key(url: str, strip_www: bool = False) -> str:
    """페이지 동일성 비교용 키."""
    p = urlparse(strip_fragment(url))
    path = p.path.rstrip("/")
    q = urlencode(sorted(parse_qsl(p.query, keep_blank_values=True)))
    base = f"{_netloc(p, strip_www)}{path}" if p.scheme != "file" else f"file:{path}"
    return base + (f"?{q}" if q else "")


def is_crawlable(url: str, base: str) -> bool:
    p, b = urlparse(url), urlparse(base)
    if p.scheme not in ("http", "https", "file"):
        return False
    if p.scheme == "file" or b.scheme == "file":
        return p.scheme == b.scheme
    if _netloc(p, True) != _netloc(b, True):
        return False
    if p.path.lower().endswith(SKIP_EXT):
        return False
    if SKIP_PATTERN.search(url):
        return False
    return True
