"""
텍스트 정규화 (닮은꼴 문자 → 표준 문자 '스켈레톤' 생성)

주의: 숫자를 무조건 영문자로 바꾸면 '2026년', '777' 같은 일반 텍스트까지
위장으로 판정되므로, 숫자 치환(leet)은 영문 단어 내부에서만 별도 변형으로 사용합니다.
"""
import re
import unicodedata
from typing import List, Tuple

from .jamo import assemble_hangul

# 보이지 않는 문자 (제로폭 공백, 방향 제어, 한글 채움 문자 등)
INVISIBLE_CHARS = (
    "\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e"
    "\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2060\u2061\u2062\u2063\u2064\u206a\u206b\u206c\u206d\u206e\u206f"
    "\u3164\ufeff\uffa0"
)
_INVISIBLE_RE = re.compile("[" + re.escape(INVISIBLE_CHARS) + "]")
_INVISIBLE_INSIDE_RE = re.compile(r"\w[" + re.escape(INVISIBLE_CHARS) + r"]+\w")

# 키릴/그리스 문자 중 라틴 문자와 모양이 같은 것
CONFUSABLES = {
    # Cyrillic
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X", "У": "Y", "Ѕ": "S", "І": "I", "Ј": "J",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i",
    "ј": "j", "ѕ": "s", "һ": "h", "ԁ": "d", "ԛ": "q", "ԝ": "w", "к": "k", "м": "m",
    "н": "h", "т": "t", "в": "b",
    # Greek
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M",
    "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X",
    "α": "a", "ο": "o", "ρ": "p", "ν": "v", "ι": "i", "κ": "k", "τ": "t", "υ": "u",
    "χ": "x", "ε": "e",
}

# 자모 옆에 붙어 자모처럼 보이게 쓰는 문자 (예: 'ㅋr지노' → 카지노)
LATIN_AS_JAMO = {
    "r": "ㅏ", "l": "ㅣ", "I": "ㅣ", "|": "ㅣ", "1": "ㅣ",
    "o": "ㅇ", "O": "ㅇ", "0": "ㅇ", "卜": "ㅏ", "口": "ㅁ", "己": "ㄹ",
}

_LEET_CHARS = "013457@$!|8"
_LEET_TABLE = str.maketrans(_LEET_CHARS, "oieastasilb")
_ASCII_TOKEN = re.compile(r"[a-z0-9@$!|]+")


def strip_invisible(text: str) -> str:
    return _INVISIBLE_RE.sub("", text)


def has_invisible_inside(text: str) -> bool:
    """글자와 글자 사이에 보이지 않는 문자가 끼어 있는지."""
    return bool(_INVISIBLE_INSIDE_RE.search(text))


def _is_hangul(ch: str) -> bool:
    o = ord(ch)
    return (0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F or 0xAC00 <= o <= 0xD7A3
            or 0xA960 <= o <= 0xA97F or 0xD7B0 <= o <= 0xD7FF)


def safe_nfkc(text: str) -> str:
    """NFKC 정규화. 단, 한글 호환 자모는 NFKC가 조합형 자모로 바꿔버리므로 제외."""
    return "".join(ch if _is_hangul(ch) else unicodedata.normalize("NFKC", ch) for ch in text)


def _is_compat_jamo(ch: str) -> bool:
    return bool(ch) and "\u3131" <= ch <= "\u318e"


def map_latin_as_jamo(text: str) -> Tuple[str, bool]:
    chars = list(text)
    changed = False
    for i, ch in enumerate(text):
        if ch in LATIN_AS_JAMO:
            prev = text[i - 1] if i > 0 else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            if _is_compat_jamo(prev) or _is_compat_jamo(nxt):
                chars[i] = LATIN_AS_JAMO[ch]
                changed = True
    return "".join(chars), changed


def skeleton(text: str) -> str:
    """닮은꼴 문자를 모두 표준 문자로 바꾸고 자모를 조합한 결과."""
    s = strip_invisible(text)
    s = safe_nfkc(s)
    s = "".join(CONFUSABLES.get(c, c) for c in s)
    s, _ = map_latin_as_jamo(s)
    s, _ = assemble_hangul(s)
    return s


def leet_variant(text: str) -> str:
    """영문 단어 내부의 숫자/기호 치환만 되돌린 변형 (예: c4sino → casino)."""
    def repl(m: re.Match) -> str:
        tok = m.group(0)
        letters = sum(c.isalpha() for c in tok)
        if letters >= 2 and any(c in _LEET_CHARS for c in tok):
            return tok.translate(_LEET_TABLE)
        return tok
    return _ASCII_TOKEN.sub(repl, text.lower())


def lookalike_signals(text: str) -> Tuple[List[str], List[str]]:
    """
    닮은꼴 문자 사용 흔적.
    strong: 그 자체로 위장 의도가 뚜렷한 신호 (전각 영숫자, 수학 기호 문자, 문자 체계 혼용 등)
    weak  : 일반 텍스트에도 흔한 신호 (원문자 등) → 새 키워드가 드러날 때만 인정
    """
    strong, weak = set(), set()
    for ch in text:
        o = ord(ch)
        if 0xFF10 <= o <= 0xFF19 or 0xFF21 <= o <= 0xFF3A or 0xFF41 <= o <= 0xFF5A:
            strong.add("전각 영숫자")
        elif 0x1D400 <= o <= 0x1D7FF:
            strong.add("수학 기호 영숫자")
        elif 0x2460 <= o <= 0x24FF or 0x1F100 <= o <= 0x1F1FF:
            weak.add("원문자")
    for tok in re.findall(r"[^\W\d_]+", text):
        has_latin = any("a" <= c.lower() <= "z" for c in tok)
        conf = [c for c in tok if c in CONFUSABLES]
        if conf and has_latin:
            strong.add("키릴/그리스 문자 혼용")
        elif conf and len(conf) == len(tok) and len(tok) >= 3:
            strong.add("키릴/그리스 문자로 영문 위장")
    _, changed = map_latin_as_jamo(safe_nfkc(text))
    if changed:
        strong.add("영문/한자를 자모처럼 사용")
    return sorted(strong), sorted(weak)
