"""
텍스트 기반 판정 (JAMO / HOMOGLYPH / 광고 여부)

판정 원칙
- JAMO     : 자모를 조합해야만 새로 드러나는 키워드가 있을 때 (한 음절만 분해한 '바카ㄹㅏ'도 포함)
- HOMOGLYPH: 닮은꼴 문자를 바로잡아야 새로 드러나는 키워드가 있거나,
             전각/문자체계 혼용 같은 뚜렷한 위장 신호 + 광고 판정일 때
- 광고 여부: 스켈레톤(모든 정규화 적용) 기준
"""
import unicodedata
from dataclasses import dataclass
from typing import Optional

from .jamo import assemble_hangul
from .normalize import (
    has_invisible_inside,
    leet_variant,
    lookalike_signals,
    skeleton,
    strip_invisible,
)
from .rules import AdMatch, analyze_ad


@dataclass
class TechniqueHit:
    technique: str
    reason: str


@dataclass
class TextAnalysis:
    original: str
    normalized: str
    ad: AdMatch
    jamo: Optional[TechniqueHit]
    homoglyph: Optional[TechniqueHit]
    invisible_inside: bool


def analyze_text(text: str) -> TextAnalysis:
    sk = skeleton(text)
    ad = analyze_ad([sk, leet_variant(sk)])

    jamo_hit = None
    homo_hit = None
    if ad.is_ad:
        plain = unicodedata.normalize("NFC", strip_invisible(text))
        assembled, made = assemble_hangul(plain)
        kw_plain = analyze_ad([plain]).keywords
        kw_assembled = analyze_ad([assembled]).keywords

        new_by_jamo = kw_assembled - kw_plain
        if made >= 1 and new_by_jamo:
            jamo_hit = TechniqueHit(
                "JAMO",
                f"자모 조합 시 '{assembled.strip()[:80]}' → 새 키워드: {', '.join(sorted(new_by_jamo))}",
            )

        strong, _weak = lookalike_signals(text)
        new_by_glyph = ad.keywords - kw_assembled
        if strong or new_by_glyph:
            why = ", ".join(strong) if strong else "닮은꼴 문자 치환"
            extra = f" → 새 키워드: {', '.join(sorted(new_by_glyph))}" if new_by_glyph else ""
            homo_hit = TechniqueHit("HOMOGLYPH", f"{why} 사용, 정규화 결과 '{sk.strip()[:80]}'{extra}")

    return TextAnalysis(
        original=text,
        normalized=sk,
        ad=ad,
        jamo=jamo_hit,
        homoglyph=homo_hit,
        invisible_inside=has_invisible_inside(text),
    )
