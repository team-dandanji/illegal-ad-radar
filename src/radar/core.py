"""
통합 엔진 코어 (IllegalAdRadar)
- URL 입력 접수
- 크롤링 및 4대 필수 유형 + 추가 유형 탐지 실행
- 붙임4 표준 스키마 준수 result.json 및 result_extra.json 파일 생성 (UTF-8, BOM 없음)
"""
import os
import json
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any

from .crawler.playwright_crawler import WebRadarCrawler
from .schemas.result_schema import (
    DetectionResult,
    ExtraDetectionResult,
    MetaInfo
)


# 한국 표준시 (KST) 타임존 설정 (UTC+9)
KST = timezone(timedelta(hours=9))


class IllegalAdRadar:
    def __init__(
        self,
        output_dir: str = ".",
        tool_version: str = "1.0.0",
        max_depth: int = 2,
        max_pages: int = 30,
        headless: bool = True
    ):
        self.output_dir = output_dir
        self.tool_version = tool_version
        self.crawler = WebRadarCrawler(
            max_depth=max_depth,
            max_pages=max_pages,
            headless=headless
        )

    def scan(self, entry_url: str, progress_callback=None) -> Dict[str, Any]:
        """
        웹사이트 스캔을 수행하고 result.json 및 result_extra.json 파일을 생성합니다.
        """
        start_time_dt = datetime.now(KST)
        start_timestamp = time.time()
        started_at_str = start_time_dt.isoformat()

        # 크롤링 및 탐지 실행
        findings, extra_findings = self.crawler.crawl_and_detect(
            entry_url, progress_callback=progress_callback
        )

        end_time_dt = datetime.now(KST)
        elapsed_sec = round(time.time() - start_timestamp, 2)
        finished_at_str = end_time_dt.isoformat()

        # 1. 적격평가용 결과 파일 (result.json) 생성
        meta = MetaInfo(
            topic="TOPIC",
            entry_url=entry_url,
            started_at=started_at_str,
            finished_at=finished_at_str,
            elapsed_sec=elapsed_sec,
            tool_version=self.tool_version
        )
        result_obj = DetectionResult(meta=meta, findings=findings)

        result_path = os.path.join(self.output_dir, "result.json")
        with open(result_path, "w", encoding="utf-8") as f:
            # indent 및 ensure_ascii=False로 깔끔한 UTF-8(BOM 없음) JSON 출력
            json.dump(result_obj.model_dump(), f, ensure_ascii=False, indent=2)

        # 2. 추가 탐지 결과 파일 (result_extra.json) 생성
        extra_result_obj = ExtraDetectionResult(meta=meta, findings=extra_findings)
        extra_result_path = os.path.join(self.output_dir, "result_extra.json")
        with open(extra_result_path, "w", encoding="utf-8") as f:
            json.dump(extra_result_obj.model_dump(), f, ensure_ascii=False, indent=2)

        return {
            "result_file": result_path,
            "extra_result_file": extra_result_path,
            "findings_count": len(findings),
            "extra_findings_count": len(extra_findings),
            "elapsed_sec": elapsed_sec,
            "data": result_obj.model_dump(),
            "extra_data": extra_result_obj.model_dump()
        }
