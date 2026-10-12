"""
실행 설정 (.env 로드)

.env 파일은 구동 파일(main.py / run.bat)이 있는 폴더에서 읽습니다.
"""
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


def app_dir() -> Path:
    """구동 파일이 위치한 폴더 (결과 파일 기본 생성 위치)."""
    if getattr(sys, "frozen", False):  # PyInstaller 등으로 패키징된 경우
        return Path(sys.executable).resolve().parent
    # src/radar/config.py -> 프로젝트 루트
    return Path(__file__).resolve().parents[2]


load_dotenv(app_dir() / ".env")


def _bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None or v.strip() == "":
        return default
    return v.strip().lower() in ("1", "true", "yes", "y", "on")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


@dataclass
class Settings:
    topic: str = "TOPIC"
    tool_version: str = "1.1.1"
    output_dir: Path = field(default_factory=app_dir)
    timeout_minutes: float = 25.0      # 공모전 상한 30분보다 여유 있게 강제 종료
    max_depth: int = 6
    max_pages: int = 500
    concurrency: int = 4
    page_timeout_sec: float = 15.0
    headless: bool = True
    block_resources: bool = True       # 이미지/폰트/미디어 차단으로 속도 향상
    crawl_iframe_src_as_page: bool = False
    browser_channel: str = ""          # "", "msedge", "chrome"

    @classmethod
    def from_env(cls) -> "Settings":
        out = os.getenv("OUTPUT_DIR", "").strip()
        output_dir = app_dir()
        if out:
            p = Path(out)
            output_dir = p if p.is_absolute() else (app_dir() / p)
        return cls(
            topic=os.getenv("TOPIC", "TOPIC").strip() or "TOPIC",
            tool_version=os.getenv("TOOL_VERSION", "1.1.1").strip() or "1.1.1",
            output_dir=output_dir.resolve(),
            timeout_minutes=_float("TIMEOUT_MINUTES", 25.0),
            max_depth=_int("MAX_DEPTH", 6),
            max_pages=_int("MAX_PAGES", 500),
            concurrency=max(1, _int("CONCURRENCY", 4)),
            page_timeout_sec=_float("PAGE_TIMEOUT_SEC", 15.0),
            headless=_bool("HEADLESS", True),
            block_resources=_bool("BLOCK_RESOURCES", True),
            crawl_iframe_src_as_page=_bool("CRAWL_IFRAME_SRC_AS_PAGE", False),
            browser_channel=os.getenv("BROWSER_CHANNEL", "").strip(),
        )
