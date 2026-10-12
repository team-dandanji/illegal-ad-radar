"""
FastAPI 대시보드 서버

- 탐지는 백그라운드 스레드에서 실행하고, 화면은 /api/status 를 1초마다 조회해 진행 상황을 표시
  (기존 버전은 async 엔드포인트 안에서 Playwright 동기 API를 호출해 실패할 수 있었음)
- 동시에 1건만 실행
"""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ..config import Settings
from ..core import EXTRA_FILE, RESULT_FILE, IllegalAdRadar

TEMPLATE = Path(__file__).parent / "templates" / "index.html"
STATIC = Path(__file__).parent / "static"
LOOPBACK = {"127.0.0.1", "::1"}
LOCAL_HOSTS = ["127.0.0.1", "localhost"]

app = FastAPI(title="Illegal Ad Radar")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)  # 조회(GET)를 포함한 모든 경로
app.mount("/static", StaticFiles(directory=STATIC), name="static")

_lock = threading.Lock()
_state = {
    "running": False,
    "started": None,
    "finished": None,
    "url": "",
    "progress": {},
    "report": None,
    "error": None,
}


class ScanRequest(BaseModel):
    url: str


def _settings() -> Settings:
    return Settings.from_env()


def _is_file(path: Path) -> bool:
    # 결과 폴더에 접근할 수 없어도(권한 등) /api/status 는 계속 응답해야 하므로 오류는 '없음'으로 처리
    try:
        return path.is_file()
    except OSError:
        return False


def _host_port(netloc: str) -> tuple:
    """'host[:port]' → (소문자 host, 포트). 포트가 없으면 http 기본 포트(80)로 본다."""
    try:
        u = urlsplit("//" + netloc)
        return (u.hostname or "").lower(), u.port or 80
    except ValueError:
        return "", None


def _same_origin(request: Request) -> None:
    """POST 요청은 이 PC에서 직접 연 대시보드가 보낸 것만 통과시킨다.

    - Host 가 127.0.0.1 / localhost + 이 서버의 포트가 아니면 거부 (DNS 리바인딩 차단)
    - Origin 이 있는데 Host 와 같은 주소(http, 같은 호스트·포트)가 아니면 거부
      (브라우저에 열린 다른 사이트가 보낸 form/fetch 차단)
    브라우저는 기본 포트(80)를 Host/Origin 에서 생략하므로 위 비교는 포트를 정규화해서 한다.
    (Host 호스트 이름만 보는 검사는 모든 경로에 TrustedHostMiddleware 로 따로 걸려 있다.)
    """
    server = request.scope.get("server")
    host = _host_port(request.headers.get("host", ""))
    if not server or host[0] not in LOCAL_HOSTS or host[1] != server[1]:
        raise HTTPException(403, "허용되지 않은 접속 주소입니다.")
    origin = request.headers.get("origin")
    if origin is not None:
        try:
            o = urlsplit(origin)
            same = o.scheme == "http" and ((o.hostname or "").lower(), o.port or 80) == host
        except ValueError:
            same = False
        if not same:
            raise HTTPException(403, "허용되지 않은 요청 출처입니다.")


def _run(url: str) -> None:
    def on_progress(p: dict) -> None:
        _state["progress"] = p

    try:
        report = IllegalAdRadar(_settings()).scan(url, progress=on_progress)
        _state["report"] = report
        _state["error"] = report.get("error")
    except Exception as e:  # 파일 쓰기 실패 등
        _state["error"] = f"{type(e).__name__}: {e}"
    finally:
        _state["finished"] = time.time()
        _state["running"] = False


@app.get("/", response_class=HTMLResponse)
def index():
    return TEMPLATE.read_text(encoding="utf-8")


@app.post("/api/scan", dependencies=[Depends(_same_origin)])
def start_scan(req: ScanRequest):
    url = (req.url or "").strip()
    if not url:
        raise HTTPException(400, "URL을 입력하세요.")
    with _lock:
        if _state["running"]:
            raise HTTPException(409, "이미 탐지가 진행 중입니다.")
        _state.update(running=True, started=time.time(), finished=None, url=url,
                      progress={}, report=None, error=None)
    threading.Thread(target=_run, args=(url,), daemon=True).start()
    return {"ok": True}


@app.get("/api/status")
def status():
    started = _state["started"]
    end = _state["finished"] or time.time()
    out = Path(_settings().output_dir)
    return {
        "running": _state["running"],
        "url": _state["url"],
        "elapsed": round(end - started, 1) if started else 0,
        "progress": _state["progress"],
        "report": None if _state["running"] else _state["report"],
        "error": _state["error"],
        "output_dir": str(out),
        # 서버를 다시 켠 뒤에도 이전에 저장된 결과를 받을 수 있게 파일 유무를 알려줌
        "saved": {"result": _is_file(out / RESULT_FILE), "extra": _is_file(out / EXTRA_FILE)},
    }


@app.post("/api/open-folder", dependencies=[Depends(_same_origin)])
def open_folder(request: Request):
    # 요청에서 경로를 받지 않고, 서버에 설정된 output_dir 만 연다. 이 PC 에서 온 요청만 허용.
    if not request.client or request.client.host not in LOOPBACK:
        raise HTTPException(403, "이 PC에서만 열 수 있습니다.")
    path = Path(_settings().output_dir)
    if not path.is_dir():
        raise HTTPException(404, "결과 폴더가 아직 없습니다.")
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=True)
        else:
            subprocess.run(["xdg-open", str(path)], check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        raise HTTPException(500, f"폴더를 열지 못했습니다: {type(e).__name__}")
    return {"ok": True}


@app.get("/api/download/{kind}")
def download(kind: str):
    name = {"result": RESULT_FILE, "extra": EXTRA_FILE}.get(kind)
    if not name:
        raise HTTPException(404)
    path = Path(_settings().output_dir) / name
    if not path.exists():
        raise HTTPException(404, f"{name} 파일이 아직 없습니다.")
    return FileResponse(path, media_type="application/json", filename=name)
