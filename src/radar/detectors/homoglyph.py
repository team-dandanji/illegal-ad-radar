"""
닮은꼴 글자 위장 (HOMOGLYPH) 탐지기
- 키릴 문자, 전각 문자, 유사 숫자/기호 등을 섞어 필터링을 회피하는 기법 탐지
- 예: "ｍｅｇａ－ＢＥＴ 첫충 30％ 지급"
"""
import unicodedata
from typing import Optional, Tuple
from .rules import HOMOGLYPH_MAP, ILLEGAL_KEYWORDS


def normalize_homoglyphs(text: str) -> Tuple[str, bool]:
    """
    호모글리프 문자를 정규화하고, 실제로 호모글리프가 포함되어 있었는지 여부를 반환합니다.
    """
    has_homoglyph = False
    normalized_chars = []
    
    # 1. 유니코드 NFKC 정규화 (전각 문자 등을 기본 영문/기호로 1차 정규화)
    nfkc_text = unicodedata.normalize('NFKC', text)
    if nfkc_text != text:
        has_homoglyph = True
        
    for char in text:
        if char in HOMOGLYPH_MAP:
            has_homoglyph = True
            normalized_chars.append(HOMOGLYPH_MAP[char])
        else:
            # NFKC 변환 결과 확인
            n_char = unicodedata.normalize('NFKC', char)
            if n_char != char:
                has_homoglyph = True
                normalized_chars.append(n_char)
            else:
                normalized_chars.append(char)
                
    normalized_str = "".join(normalized_chars)
    return normalized_str, has_homoglyph


def detect_homoglyph(text: str) -> Optional[Tuple[bool, str]]:
    """
    텍스트에 HOMOGLYPH 기법이 사용되었고 불법 광고 키워드가 검출되는지 판별합니다.
    Returns: (is_detected, matched_keyword) 또는 None
    """
    if not text or len(text.strip()) == 0:
        return None
        
    normalized_text, has_homoglyph = normalize_homoglyphs(text)
    
    if not has_homoglyph:
        return None
        
    normalized_lower = normalized_text.lower()
    for kw in ILLEGAL_KEYWORDS:
        if kw.lower() in normalized_lower:
            return True, kw
            
    return None
