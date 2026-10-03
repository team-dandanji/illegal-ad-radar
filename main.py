"""
공공 웹사이트 불법광고 탐지 도구 진입점 (main.py)
- CLI 모드: python main.py <URL>  (적격평가 자동화용)
- UI 대시보드 모드: python main.py --ui (정성평가 및 사용자 실무용)
"""
import sys
import os
import argparse
import webbrowser
from dotenv import load_dotenv

# .env 로드
load_dotenv()

# src 모듈 경로 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from radar.core import IllegalAdRadar


def run_cli(url: str, output_dir: str = "."):
    print("=" * 65)
    print(" [공공 웹사이트 불법광고 탐지 도구 - Radar Scanner] ")
    print(f" * 점검 대상 진입 URL : {url}")
    print(f" * 결과 파일 저장 경로: {os.path.abspath(output_dir)}")
    print("=" * 65)

    radar = IllegalAdRadar(output_dir=output_dir)

    def print_progress(current_url, page_count, found_count):
        print(f" [탐색 중] ({page_count}페이지) {current_url} -> 누적 검출 {found_count}건")

    scan_result = radar.scan(url, progress_callback=print_progress)

    print("\n" + "=" * 65)
    print(" [탐지 완료 결과 요약]")
    print(f" - 총 소요 시간     : {scan_result['elapsed_sec']} 초")
    print(f" - 주요 유형 검출   : {scan_result['findings_count']} 건 (result.json 생성)")
    print(f" - 추가 제안 검출   : {scan_result['extra_findings_count']} 건 (result_extra.json 생성)")
    print("=" * 65)
    print(f" 생성 완료: {os.path.abspath(scan_result['result_file'])}")
    print(f" 생성 완료: {os.path.abspath(scan_result['extra_result_file'])}")
    print("=" * 65)


def run_ui(host: str = "127.0.0.1", port: int = 8000):
    import uvicorn
    url = f"http://{host}:{port}"
    print("=" * 65)
    print(f" 대시보드 웹 UI 서버 실행: {url}")
    print(" 브라우저를 자동으로 엽니다...")
    print("=" * 65)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    uvicorn.run("radar.ui.app:app", host=host, port=port, reload=False)


def main():
    parser = argparse.ArgumentParser(description="공공 웹사이트 불법광고 탐지 도구")
    parser.add_argument("entry_url", nargs="?", help="점검 대상 웹사이트 진입 URL")
    parser.add_argument("--url", dest="opt_url", help="점검 대상 웹사이트 진입 URL")
    parser.add_argument("--ui", action="store_true", help="웹 UI 대시보드 모드로 실행")
    parser.add_argument("--host", default="127.0.0.1", help="UI 서버 호스트")
    parser.add_argument("--port", type=int, default=8000, help="UI 서버 포트")
    parser.add_argument("--output", default=".", help="result.json 생성 경로 (기본: 현재 폴더)")

    args = parser.parse_args()

    target_url = args.entry_url or args.opt_url

    if args.ui or (not target_url and len(sys.argv) == 1):
        run_ui(host=args.host, port=args.port)
    elif target_url:
        run_cli(target_url, output_dir=args.output)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
