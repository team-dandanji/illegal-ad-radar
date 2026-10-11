"""
공공 웹사이트 불법광고 탐지 도구 - 진입점

  python main.py <URL>      : CLI 탐지 (result.json / result_extra.json 생성 후 종료)
  python main.py            : 웹 대시보드 실행 (브라우저 자동 열림)
  python main.py --ui       : 웹 대시보드 실행
"""
import argparse
import logging
import os
import sys
import threading
import webbrowser
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")  # 콘솔 인코딩에서 표현 못하는 문자로 죽지 않도록
    except Exception:
        pass

from radar.config import Settings  # noqa: E402
from radar.core import IllegalAdRadar  # noqa: E402


def run_cli(url: str, settings: Settings) -> int:
    print("=" * 64)
    print(" 공공 웹사이트 불법광고 탐지 도구")
    print(f" 진입 URL      : {url}")
    print(f" 결과 파일 위치: {settings.output_dir}")
    print(f" 시간 상한     : {settings.timeout_minutes}분")
    print("=" * 64)

    def progress(p: dict) -> None:
        cur = (p.get("current_url") or "")[:90]
        print(f"\r [{p.get('pages_done', 0):>4}페이지 · 대기 {p.get('queued', 0):>4} · 검출 {p.get('findings', 0):>3}] {cur:<90}",
              end="", flush=True)

    report = IllegalAdRadar(settings).scan(url, progress=progress)
    print()
    counts = Counter(f["technique"] for f in report["findings"])
    print("=" * 64)
    print(f" 소요 시간   : {report['meta']['elapsed_sec']}초 ({report['pages_visited']}페이지)")
    print(f" 주요 유형   : {len(report['findings'])}건  " + "  ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f" 추가 유형   : {len(report['extra_findings'])}건")
    print(f" result.json       → {report['result_file']}")
    print(f" result_extra.json → {report['extra_result_file']}")
    if report["error"]:
        print(f" [오류] {report['error']}")
    print("=" * 64)
    return 1 if report["error"] else 0


def run_ui(host: str, port: int, open_browser: bool) -> None:
    import uvicorn

    from radar.ui.app import app

    url = f"http://{host}:{port}"
    print(f" 대시보드: {url}  (종료: Ctrl+C)")
    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=host, port=port, log_level="warning")


def main() -> None:
    parser = argparse.ArgumentParser(description="공공 웹사이트 불법광고 탐지 도구")
    parser.add_argument("url", nargs="?", help="점검 대상 웹사이트 진입 URL")
    parser.add_argument("--ui", action="store_true", help="웹 대시보드 실행")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true", help="대시보드 실행 시 브라우저 자동 열기 안 함")
    parser.add_argument("--output", help="결과 파일 생성 폴더 (기본: 구동 파일 폴더)")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    settings = Settings.from_env()
    if args.output:
        from pathlib import Path
        settings.output_dir = Path(args.output).resolve()

    if args.url and not args.ui:
        sys.exit(run_cli(args.url, settings))
    run_ui(args.host, args.port, not args.no_browser)


if __name__ == "__main__":
    main()
