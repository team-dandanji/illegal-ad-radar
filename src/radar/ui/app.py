"""
FastAPI 대시보드 서버

- 탐지는 백그라운드 스레드에서 실행하고, 화면은 /api/status 를 1초마다 조회해 진행 상황을 표시
  (기존 버전은 async 엔드포인트 안에서 Playwright 동기 API를 호출해 실패할 수 있었음)
- 동시에 1건만 실행
"""
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from ..config import Settings
from ..core import EXTRA_FILE, RESULT_FILE, IllegalAdRadar

TEMPLATE = Path(__file__).parent / "templates" / "index.html"

app = FastAPI(title="Illegal Ad Radar")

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


@app.post("/api/scan")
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
    return {
        "running": _state["running"],
        "url": _state["url"],
        "elapsed": round(end - started, 1) if started else 0,
        "progress": _state["progress"],
        "report": None if _state["running"] else _state["report"],
        "error": _state["error"],
        "output_dir": str(_settings().output_dir),
    }


@app.get("/api/download/{kind}")
def download(kind: str):
    name = {"result": RESULT_FILE, "extra": EXTRA_FILE}.get(kind)
    if not name:
        raise HTTPException(404)
    path = Path(_settings().output_dir) / name
    if not path.exists():
        raise HTTPException(404, f"{name} 파일이 아직 없습니다.")
    return FileResponse(path, media_type="application/json", filename=name)
