"""
추가 제안 은닉 기법 탐지기 (result_extra.json 용)
- 제로 너비 문자 은닉 (ZERO_WIDTH_SPACE: \\u200b, \\u200c, \\u200d, \\ufeff 등)
- 데이터 속성/난독화 은닉 (ATTRIBUTE_STUFFING: aria-label, data-*, alt 등)
- Base64/인코딩 난독화 은닉
"""
import re
import base64
from typing import Optional, Tuple
from .rules import ILLEGAL_KEYWORDS


# 제로 너비 공백 문자 패턴
ZERO_WIDTH_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff', '\u2060']


def detect_zero_width_space(text: str) -> Optional[Tuple[bool, str, str]]:
    """
    텍스트 내 제로 너비 공백이 포함되어 있어 필터링을 우회하는지 검출
    """
    has_zw = any(zw in text for zw in ZERO_WIDTH_CHARS)
    if not has_zw:
        return None

    cleaned_text = text
    for zw in ZERO_WIDTH_CHARS:
        cleaned_text = cleaned_text.replace(zw, '')

    for kw in ILLEGAL_KEYWORDS:
        if kw.lower() in cleaned_text.lower():
            return True, kw, "ZERO_WIDTH_SPACE_CONCEALMENT"

    return None


def detect_attribute_stuffing(tag_attrs: dict) -> Optional[Tuple[bool, str, str]]:
    """
    사용자 눈에 직접 보이지 않는 HTML 속성(aria-label, title, alt, data-*)에 삽입된 불법광고 탐지
    """
    target_attrs = ["aria-label", "title", "alt", "data-ad", "data-info", "placeholder"]
    for attr in target_attrs:
        val = tag_attrs.get(attr, "")
        if isinstance(val, str) and val:
            for kw in ILLEGAL_KEYWORDS:
                if kw.lower() in val.lower():
                    return True, kw, f"HIDDEN_ATTRIBUTE_STUFFING({attr})"

    return None
