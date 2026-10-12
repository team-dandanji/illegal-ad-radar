"""
자모 분해(JAMO) 복원기

- 'ㅋㅏㅈㅣㄴㅗ' 처럼 음절을 자모로 쪼갠 문자열을 완성형 음절로 다시 조합합니다.
- 겹모음(ㅘ, ㅝ ...)과 겹받침(ㄳ, ㄺ ...)도 조합합니다.
- 자모 사이의 공백·구분 기호('ㅋ ㅏ ㅈ ㅣ', 'ㅋ.ㅏ.ㅈ.ㅣ')는 제거 후 조합합니다.
"""
import re
import unicodedata
from typing import Tuple

CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ",
        "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

CHO_IDX = {c: i for i, c in enumerate(CHO)}
JUNG_IDX = {c: i for i, c in enumerate(JUNG)}
JONG_IDX = {c: i for i, c in enumerate(JONG) if c}

VOWEL_COMB = {
    ("ㅗ", "ㅏ"): "ㅘ", ("ㅗ", "ㅐ"): "ㅙ", ("ㅗ", "ㅣ"): "ㅚ",
    ("ㅜ", "ㅓ"): "ㅝ", ("ㅜ", "ㅔ"): "ㅞ", ("ㅜ", "ㅣ"): "ㅟ", ("ㅡ", "ㅣ"): "ㅢ",
}
FINAL_COMB = {
    ("ㄱ", "ㅅ"): "ㄳ", ("ㄴ", "ㅈ"): "ㄵ", ("ㄴ", "ㅎ"): "ㄶ", ("ㄹ", "ㄱ"): "ㄺ",
    ("ㄹ", "ㅁ"): "ㄻ", ("ㄹ", "ㅂ"): "ㄼ", ("ㄹ", "ㅅ"): "ㄽ", ("ㄹ", "ㅌ"): "ㄾ",
    ("ㄹ", "ㅍ"): "ㄿ", ("ㄹ", "ㅎ"): "ㅀ", ("ㅂ", "ㅅ"): "ㅄ",
}

# 자모 사이의 공백·구분 기호('ㅋ ㅏ', 'ㅋ.ㅏ', 'ㅋ-ㅏ', 'ㅋ_ㅏ' ...)는 제거 후 조합
# ('|' 는 'ㅣ' 대용 문자로 쓰이므로 구분 기호에서 제외)
_SPACE_BETWEEN_JAMO = re.compile(r"(?<=[\u3131-\u318e])[\s.,·•\-_/*~+:;]+(?=[\u3131-\u318e])")
_COMPAT_JAMO = re.compile(r"[\u3131-\u318e]")


def assemble_hangul(text: str) -> Tuple[str, int]:
    """자모 문자열을 완성형으로 조합. (조합 결과, 새로 만든 음절 수) 반환."""
    s = unicodedata.normalize("NFC", text)  # 조합형 자모(U+1100대)는 NFC로 결합
    s = _SPACE_BETWEEN_JAMO.sub("", s)
    out = []
    made = 0
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in CHO_IDX and i + 1 < n and s[i + 1] in JUNG_IDX:
            v = s[i + 1]
            j = i + 2
            if j < n and (v, s[j]) in VOWEL_COMB:
                v = VOWEL_COMB[(v, s[j])]
                j += 1
            final = ""
            # 다음 자음은 뒤에 모음이 오지 않을 때만 받침
            if j < n and s[j] in JONG_IDX and not (j + 1 < n and s[j + 1] in JUNG_IDX):
                final = s[j]
                k = j + 1
                if k < n and (final, s[k]) in FINAL_COMB and not (k + 1 < n and s[k + 1] in JUNG_IDX):
                    final = FINAL_COMB[(final, s[k])]
                    k += 1
                j = k
            code = 0xAC00 + (CHO_IDX[c] * 21 + JUNG_IDX[v]) * 28 + (JONG.index(final) if final else 0)
            out.append(chr(code))
            made += 1
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out), made


def count_compat_jamo(text: str) -> int:
    return len(_COMPAT_JAMO.findall(text))
