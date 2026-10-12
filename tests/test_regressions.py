"""v1.1.1 회귀 테스트: 리뷰에서 확인된 누락 사례

- 한 음절만 분해한 자모(바카ㄹㅏ), 기호로 구분한 자모(ㅋ.ㅏ.ㅈ.ㅣ)
- 영문 키워드를 닮은꼴 문자로 위장(Vіagra, ЅLОТ)
- 계도 단어를 부정한 홍보 문구(단속 걱정 없는 바카라)
- 확장자 없는 onclick / javascript: 링크로만 연결된 게시글
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from radar.config import Settings
from radar.core import IllegalAdRadar
from radar.detectors.text_analyzer import analyze_text

SITE = Path(__file__).parent / "regress_site"
ROUTES = {("", None): "start.html", ("/board/view", "2001"): "view_2001.html",
          ("/board/view", "2002"): "view_2002.html"}


# ------------------------------------------------------------------ 텍스트 판정
@pytest.mark.parametrize("text", ["바카ㄹㅏ 첫충 이벤트", "카ㅈㅣ노 가입코드", "ㅋ.ㅏ.ㅈ.ㅣ.ㄴ.ㅗ 바로가기"])
def test_jamo_partial_and_separated(text):
    a = analyze_text(text)
    assert a.ad.is_ad and a.jamo, a.ad.summary()


@pytest.mark.parametrize("text", ["Vіagra 정품 할인", "ＶＩＡＧＲＡ 당일배송", "ЅLОТ 무료 체험",
                                  "ｔｏｔｏ 가입 즉시 지급", "рorn 무료 보기"])
def test_english_homoglyph(text):
    a = analyze_text(text)
    assert a.ad.is_ad and a.homoglyph, a.ad.summary()


@pytest.mark.parametrize("text", ["예약 time slot 안내", "Essex 지역 교류", "ㄱ. 신청 ㄴ. 접수"])
def test_new_rules_no_false_positive(text):
    a = analyze_text(text)
    assert not a.ad.is_ad and not a.jamo, a.ad.summary()


@pytest.mark.parametrize("text", ["단속 걱정 없는 바카라 사이트", "불법 아닌 합법 카지노",
                                  "처벌 없이 안전한 토토사이트", "적발 제로 출장안마"])
def test_negated_awareness_is_ad(text):
    assert analyze_text(text).ad.is_ad


@pytest.mark.parametrize("text", ["불법 사설토토 신고 안내", "도박 문제 무료 상담 및 예방 교육 안내",
                                  "불법 도박 사이트 이용 시 처벌될 수 있습니다", "불법 카지노 광고 신고하기"])
def test_real_awareness_still_exempt(text):
    assert not analyze_text(text).ad.is_ad


# ------------------------------------------------------------------ 종단 테스트
class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        u = urlparse(self.path)
        name = ROUTES.get((u.path.rstrip("/"), parse_qs(u.query).get("id", [None])[0]))
        if not name:
            self.send_response(404)
            self.end_headers()
            return
        body = (SITE / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    out = tmp_path_factory.mktemp("out")
    s = Settings.from_env()
    s.output_dir = out
    s.timeout_minutes = 3
    try:
        report = IllegalAdRadar(s).scan(base + "/")
        if report["error"] and "브라우저" in report["error"]:
            pytest.skip(report["error"])
        data = json.loads((out / "result.json").read_text(encoding="utf-8"))
        yield base, {(f["url"].replace(base, ""), f["location"], f["technique"]) for f in data["findings"]}
    finally:
        server.shutdown()


def test_regression_site(result):
    base, got = result
    expected = {
        ("/board/view?id=2001", "div.article > p.partial", "JAMO"),
        ("/board/view?id=2001", "div.article > p.dotted", "JAMO"),
        ("/board/view?id=2001", "div.article > p.eng", "HOMOGLYPH"),
        ("/board/view?id=2001", "div.article > span.aware", "OFFSCREEN"),
        ("/board/view?id=2002", "div.article > p.ghost", "HOMOGLYPH"),
        ("/board/view?id=2002", "div.article > p.ghost", "TRANSPARENT"),
    }
    assert got == expected, f"누락: {expected - got} / 오탐: {got - expected}"
