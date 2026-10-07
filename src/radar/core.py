"""
탐지 엔진 진입점 (IllegalAdRadar)

- 크롤링/탐지 실행
- (url + location + technique) 단위 중복 제거
- result.json / result_extra.json 을 구동 파일 폴더에 UTF-8(BOM 없음)으로 생성
  (오류나 시간 초과가 나도 그때까지의 결과로 반드시 파일을 생성)
"""
import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List, Optional

from .config import Settings
from .crawler.crawler import Crawler, RawFinding
from .schemas.result_schema import (
    DetectionResult,
    ExtraDetectionResult,
    ExtraFindingItem,
    FindingItem,
    MetaInfo,
)

logger = logging.getLogger(__name__)
KST = timezone(timedelta(hours=9))
RESULT_FILE = "result.json"
EXTRA_FILE = "result_extra.json"


def _dedupe(items: List[RawFinding]) -> List[RawFinding]:
    seen = {}
    for f in items:
        seen.setdefault(f.key(), f)
    return sorted(seen.values(), key=lambda f: (f.url, f.location, f.technique, f.extra_finding or ""))


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fp:  # utf-8 = BOM 없음
        json.dump(obj, fp, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


class IllegalAdRadar:
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings.from_env()

    def scan(self, entry_url: str, progress: Optional[Callable[[dict], None]] = None) -> dict:
        """동기 실행 (CLI / UI 스레드에서 호출). Windows 에서는 Proactor 루프가 필요."""
        loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
        try:
            return loop.run_until_complete(self.scan_async(entry_url, progress))
        finally:
            loop.close()

    async def scan_async(self, entry_url: str, progress: Optional[Callable[[dict], None]] = None) -> dict:
        s = self.settings
        entry_url = entry_url.strip()
        started = datetime.now(KST)
        t0 = time.monotonic()
        deadline = t0 + max(30.0, s.timeout_minutes * 60 - 15)  # 파일 기록 여유 15초

        crawler = Crawler(s, progress)
        error = None
        try:
            await crawler.run(entry_url, deadline)
        except Exception as e:
            logger.exception("scan failed")
            error = str(e)

        finished = datetime.now(KST)
        elapsed = round(time.monotonic() - t0, 2)
        return self._write(entry_url, started, finished, elapsed, crawler, error)

    def _write(self, entry_url, started, finished, elapsed, crawler: Crawler, error) -> dict:
        s = self.settings
        meta = MetaInfo(
            topic=s.topic,
            entry_url=entry_url,
            started_at=started.isoformat(timespec="seconds"),
            finished_at=finished.isoformat(timespec="seconds"),
            elapsed_sec=elapsed,
            tool_version=s.tool_version,
        )
        main = _dedupe(crawler.findings)
        extra = _dedupe(crawler.extras)

        items = [FindingItem(id=f"f_{n:03d}", url=f.url, location=f.location,
                             evidence_text=f.evidence_text, technique=f.technique)
                 for n, f in enumerate(main, 1)]
        extra_items = [ExtraFindingItem(id=f"e_{n:03d}", url=f.url, location=f.location,
                                        evidence_text=f.evidence_text, extra_finding=f.extra_finding or "ETC")
                       for n, f in enumerate(extra, 1)]

        result = DetectionResult(meta=meta, findings=items).model_dump()
        extra_result = ExtraDetectionResult(meta=meta, findings=extra_items).model_dump()

        out_dir = Path(s.output_dir)
        result_path = out_dir / RESULT_FILE
        extra_path = out_dir / EXTRA_FILE
        _write_json(result_path, result)
        _write_json(extra_path, extra_result)

        def detail(item: dict, f: RawFinding) -> dict:
            d = dict(item)
            d["reason"] = f.reason
            d["normalized"] = f.normalized
            return d

        return {
            "meta": result["meta"],
            "findings": result["findings"],
            "extra_findings": extra_result["findings"],
            "details": [detail(it, f) for it, f in zip(result["findings"], main)],
            "extra_details": [detail(it, f) for it, f in zip(extra_result["findings"], extra)],
            "pages_visited": crawler.stats.pages_done,
            "errors": crawler.stats.errors[:50],
            "error": error,
            "result_file": str(result_path),
            "extra_result_file": str(extra_path),
        }
