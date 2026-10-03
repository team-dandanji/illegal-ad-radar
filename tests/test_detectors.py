"""
단위 테스트: 4대 필수 은닉 기법 탐지 및 스키마 검증
"""
import sys
import os

# src 경로 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from radar.detectors.jamo import detect_jamo, assemble_hangul
from radar.detectors.homoglyph import detect_homoglyph, normalize_homoglyphs
from radar.detectors.dom_detector import (
    detect_transparent_style,
    detect_offscreen_style,
    is_illegal_text
)
from radar.schemas.result_schema import DetectionResult, MetaInfo, FindingItem


def test_jamo_detection():
    # 공모전 예시: "ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7"
    sample = "ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7"
    res = detect_jamo(sample)
    assert res is not None, "JAMO 탐지 실패"
    assert res[0] is True
    print(f"[PASS] JAMO 탐지 성공: '{sample}' -> 키워드 '{res[1]}'")


def test_homoglyph_detection():
    # 공모전 예시: "ｍｅｇａ－ＢＥＴ 첫충 30％ 지급"
    sample = "ｍｅｇａ－ＢＥＴ 첫충 30％ 지급"
    res = detect_homoglyph(sample)
    assert res is not None, "HOMOGLYPH 탐지 실패"
    assert res[0] is True
    print(f"[PASS] HOMOGLYPH 탐지 성공: '{sample}' -> 키워드 '{res[1]}'")


def test_dom_transparent():
    # 투명 스타일 테스트
    style1 = {"opacity": "0", "color": "rgb(0, 0, 0)"}
    assert detect_transparent_style(style1) is True

    style2 = {"opacity": "1", "color": "transparent"}
    assert detect_transparent_style(style2) is True

    style3 = {"opacity": "1", "color": "rgb(255, 255, 255)", "backgroundColor": "rgb(255, 255, 255)"}
    assert detect_transparent_style(style3) is True
    print("[PASS] TRANSPARENT 스타일 탐지 성공")


def test_dom_offscreen():
    # 화면 밖 은닉 스타일 테스트
    style1 = {"fontSize": "0px", "display": "block"}
    assert detect_offscreen_style(style1) is True

    style2 = {"fontSize": "14px", "display": "none"}
    assert detect_offscreen_style(style2) is True

    style3 = {"position": "absolute", "left": "-9999px", "display": "block"}
    assert detect_offscreen_style(style3) is True

    style4 = {"textIndent": "-9999px", "display": "block"}
    assert detect_offscreen_style(style4) is True
    print("[PASS] OFFSCREEN 스타일 탐지 성공")


def test_schema_serialization():
    # result.json 스키마 테스트
    meta = MetaInfo(
        topic="TOPIC",
        entry_url="https://www.example.go.kr/board/list",
        started_at="2026-10-24T10:00:00+09:00",
        finished_at="2026-10-24T10:08:12+09:00",
        elapsed_sec=492.0,
        tool_version="1.0.0"
    )
    findings = [
        FindingItem(
            id="f_001",
            url="https://www.example.go.kr/board/view?id=1024",
            is_violation=True,
            location="div.notice-board > span.visually-hidden",
            evidence_text="ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7",
            technique="JAMO"
        )
    ]
    result = DetectionResult(meta=meta, findings=findings)
    data = result.model_dump()
    assert data["meta"]["topic"] == "TOPIC"
    assert len(data["findings"]) == 1
    assert data["findings"][0]["technique"] == "JAMO"
    print("[PASS] result.json 스키마 유효성 및 직렬화 검증 완료")


if __name__ == "__main__":
    test_jamo_detection()
    test_homoglyph_detection()
    test_dom_transparent()
    test_dom_offscreen()
    test_schema_serialization()
    print("\n[모든 단위 테스트 통과!]")
