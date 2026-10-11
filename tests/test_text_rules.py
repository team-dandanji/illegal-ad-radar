"""텍스트 판정 규칙 단위 테스트 (정탐 + 오탐 방지)"""
import pytest

from radar.crawler.urls import url_key
from radar.detectors.jamo import assemble_hangul
from radar.detectors.text_analyzer import analyze_text


@pytest.mark.parametrize("text", [
    "ㅋㅏㅈㅣㄴㅗ ㅂㅗㄴㅓㅅㅡ 코드 LUCKY7",
    "ㅌㅗㅌㅗ ㅅㅏㅇㅣㅌㅡ ㄱㅏㅇㅣㅂ ㅋㅗㄷㅡ 777",
])
def test_jamo(text):
    a = analyze_text(text)
    assert a.ad.is_ad and a.jamo and not a.homoglyph


@pytest.mark.parametrize("text", [
    "ｍｅｇａ－ＢＥＴ 첫충 30％ 지급",
    "Саsinо 바카라 첫충 이벤트",
    "ㅋr지노 가입코드",
    "c4sino 무료",
])
def test_homoglyph(text):
    a = analyze_text(text)
    assert a.ad.is_ad and a.homoglyph and not a.jamo


@pytest.mark.parametrize("text", [
    "먹튀검증 안전놀이터 상담 텔레그램 @promo_777",
    "무료 슬롯 체험 바로가기",
])
def test_plain_ad(text):
    a = analyze_text(text)
    assert a.ad.is_ad and not a.jamo and not a.homoglyph


@pytest.mark.parametrize("text", [
    "온라인 민원 신청", "본문 바로가기 가이드라인", "오피스 대여 안내", "포커스 이동",
    "많을수록 좋다", "환전 안내(외환)", "2026년 온라인 교육", "근무일수 산정 기준",
    "성인 교육 무료 체험 프로그램", "카카오톡 무료 상담 신청", "전기차 첫 충전 무료 이벤트",
    "불법 사설토토 신고 안내", "도박 문제 무료 상담 및 예방 교육", "２０２６년 예산 공고",
    "（주）한국정보 ① 10월", "어린이 놀이터 안전 점검", "ㅋㅋㅋ 좋은 정보 감사합니다",
    "문의: hong@example.go.kr", "예약 슬롯 선택",
])
def test_no_false_positive(text):
    a = analyze_text(text)
    assert not a.ad.is_ad, a.ad.summary()


def test_assemble_compound():
    assert assemble_hangul("ㄷㅏㄹㄱ ㄱㅘㄴ")[0] == "닭관"
    assert assemble_hangul("ㅎㅘㄴㅈㅓㄴ")[0] == "환전"


def test_url_key_rules():
    assert url_key("https://a.go.kr/b/?id=1&n=2#x") == url_key("http://a.go.kr/b?n=2&id=1")
    assert url_key("https://a.go.kr/v?id=1024") != url_key("https://a.go.kr/v?id=1180")
