"""
FastAPI 기반 대시보드 서버
"""
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from ..core import IllegalAdRadar

app = FastAPI(title="Illegal Ad Radar Dashboard")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
radar = IllegalAdRadar(output_dir=".")


class ScanRequest(BaseModel):
    url: str


@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    html_file = os.path.join(TEMPLATES_DIR, "index.html")
    if not os.path.exists(html_file):
        raise HTTPException(status_code=404, detail="Template not found")
    with open(html_file, "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/scan")
async def run_scan(req: ScanRequest):
    if not req.url:
        raise HTTPException(status_code=400, detail="URL이 필요합니다.")
    result = radar.scan(req.url)
    return result


@app.get("/api/download/result")
async def download_result():
    path = os.path.join(".", "result.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="result.json 파일이 아직 생성되지 않았습니다.")
    return FileResponse(path, media_type="application/json", filename="result.json")


@app.get("/api/download/extra")
async def download_extra():
    path = os.path.join(".", "result_extra.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="result_extra.json 파일이 아직 생성되지 않았습니다.")
    return FileResponse(path, media_type="application/json", filename="result_extra.json")
