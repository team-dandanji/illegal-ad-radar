"""
자모 분해 (JAMO) 탐지기
- 한글 음절을 초성, 중성, 종성 단위로 쪼개어 키워드 필터링을 우회하는 기법 탐지
- 예: "ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7"
"""
import re
from typing import Optional, Tuple
from .rules import CHOSUNG_LIST, JUNGSUNG_LIST, JONGSUNG_LIST, ILLEGAL_KEYWORDS


# 호환용 자모(0x3131~0x3163)를 초성/중성/종성 인덱스로 매핑
CHOSUNG_MAP = {ch: i for i, ch in enumerate(CHOSUNG_LIST)}
JUNGSUNG_MAP = {ch: i for i, ch in enumerate(JUNGSUNG_LIST)}
JONGSUNG_MAP = {ch: i for i, ch in enumerate(JONGSUNG_LIST)}


def assemble_hangul(jamo_sequence: str) -> str:
    """
    분해된 자모 문자열을 완성형 한글 음절로 조합합니다.
    """
    result = []
    i = 0
    chars = list(jamo_sequence)
    length = len(chars)

    while i < length:
        ch = chars[i]
        
        # 1. 초성 확인
        if ch in CHOSUNG_MAP:
            cho_idx = CHOSUNG_MAP[ch]
            
            # 다음 글자가 중성인지 확인
            if i + 1 < length and chars[i + 1] in JUNGSUNG_MAP:
                jung_idx = JUNGSUNG_MAP[chars[i + 1]]
                i += 2
                
                # 다다음 글자가 종성인지 확인 (단, 그 다음 글자가 또 중성이면 종성이 아니라 다음 글자의 초성일 가능성 고려)
                jong_idx = 0
                if i < length and chars[i] in JONGSUNG_MAP:
                    # 다음 글자가 모음이 아니면 종성으로 결합
                    if not (i + 1 < length and chars[i + 1] in JUNGSUNG_MAP):
                        jong_idx = JONGSUNG_MAP[chars[i]]
                        i += 1
                        
                # 유니코드 한글 음절 계산: AC00 + (초성*21 + 중성)*28 + 종성
                code = 0xAC00 + (cho_idx * 21 + jung_idx) * 28 + jong_idx
                result.append(chr(code))
                continue
            else:
                result.append(ch)
                i += 1
        else:
            result.append(ch)
            i += 1

    return "".join(result)


def has_jamo_decomposition(text: str) -> bool:
    """
    단독 자음 또는 모음이 연속되거나 공백을 두고 나열되어 있는지 확인합니다.
    """
    # ㄱ-ㅎ ㅏ-ㅣ 패턴이 2개 이상 인접하거나 공백과 함께 있는 경우
    jamo_pattern = r'[ㄱ-ㅎㅏ-ㅣ]{2,}|[ㄱ-ㅎㅏ-ㅣ](\s*[ㄱ-ㅎㅏ-ㅣ])+'
    return bool(re.search(jamo_pattern, text))


def detect_jamo(text: str) -> Optional[Tuple[bool, str]]:
    """
    텍스트에 자모 분해 기법이 적용되어 있고, 복원 시 불법 광고 키워드가 검출되는지 판별합니다.
    """
    if not text or not has_jamo_decomposition(text):
        return None
        
    # 공백 제거 및 자모 조합 시도
    # 공백을 유지한 채 조합 & 공백 제거 후 조합 둘 다 체크
    assembled_preserve = assemble_hangul(text)
    assembled_compressed = assemble_hangul(re.sub(r'\s+', '', text))
    
    for kw in ILLEGAL_KEYWORDS:
        kw_clean = re.sub(r'\s+', '', kw)
        if kw in assembled_preserve or kw_clean in assembled_compressed:
            return True, kw
            
    return None
