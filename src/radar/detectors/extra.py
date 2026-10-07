"""
추가 탐지 유형 (result_extra.json, technique="ETC")

- HIDDEN_ATTRIBUTE_AD   : 화면에 보이지 않는 속성(title, alt, aria-label, data-*)에 넣은 광고 문구
- ZERO_WIDTH_CHAR       : 글자 사이에 제로폭 문자를 끼워 키워드 필터를 우회
- SCREEN_READER_ONLY_AD : clip:rect(0,0,0,0) / 1px 영역 등 스크린리더 전용 숨김 기법에 넣은 광고
- VISIBLE_PLAIN_AD      : 은닉 없이 그대로 노출된 광고 문구

(뒤의 두 가지는 crawler 에서 DOM 분석 결과와 함께 판정합니다.)
"""
from typing import Dict, List, Tuple

from .text_analyzer import analyze_text

EXTRA_ATTRIBUTE = "HIDDEN_ATTRIBUTE_AD"
EXTRA_ZERO_WIDTH = "ZERO_WIDTH_CHAR"
EXTRA_SR_ONLY = "SCREEN_READER_ONLY_AD"
EXTRA_VISIBLE = "VISIBLE_PLAIN_AD"


def check_attributes(attrs: Dict[str, str]) -> List[Tuple[str, str, str]]:
    """광고로 판정된 속성 목록 [(속성명, 값, 판정근거)]"""
    hits = []
    for name, value in (attrs or {}).items():
        if not isinstance(value, str) or len(value.strip()) < 2:
            continue
        a = analyze_text(value)
        if a.ad.is_ad:
            hits.append((name, value, a.ad.summary()))
    return hits
