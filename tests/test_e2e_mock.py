"""모의 사이트 종단 테스트: 실제 브라우저로 크롤링 → result.json 생성 → 공식 규칙으로 채점"""
import json
from pathlib import Path

import pytest

from evaluate import evaluate
from mock_server import start_server
from radar.config import Settings
from radar.core import IllegalAdRadar

MOCK = Path(__file__).parent / "mock_site"


@pytest.fixture(scope="module")
def scan(tmp_path_factory):
    server, base = start_server()
    out = tmp_path_factory.mktemp("out")
    s = Settings.from_env()
    s.output_dir = out
    s.timeout_minutes = 3
    try:
        report = IllegalAdRadar(s).scan(base + "/")
        if report["error"] and "브라우저" in report["error"]:
            pytest.skip(report["error"])
        yield base, out, report
    finally:
        server.shutdown()


def test_result_file_format(scan):
    _, out, _ = scan
    raw = (out / "result.json").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")  # BOM 없음
    data = json.loads(raw.decode("utf-8"))
    assert set(data) == {"meta", "findings"}
    assert {"topic", "entry_url", "started_at", "finished_at", "elapsed_sec"} <= set(data["meta"])
    ids = [f["id"] for f in data["findings"]]
    assert len(ids) == len(set(ids))
    for f in data["findings"]:
        assert f["technique"] in {"HOMOGLYPH", "JAMO", "TRANSPARENT", "OFFSCREEN"}


def test_scores_perfect_on_mock(scan):
    base, out, _ = scan
    answer = json.loads((MOCK / "answer.json").read_text(encoding="utf-8").replace("{BASE}", base))
    r = evaluate(out / "result.json", answer)
    assert r["fp"] == [] and r["fn"] == [], r


def test_extra_types(scan):
    _, _, report = scan
    kinds = {f["extra_finding"] for f in report["extra_findings"]}
    assert {"HIDDEN_ATTRIBUTE_AD", "ZERO_WIDTH_CHAR", "SCREEN_READER_ONLY_AD", "VISIBLE_PLAIN_AD"} <= kinds
