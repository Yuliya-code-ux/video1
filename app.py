"""Веб-приложение: видео → PDF + текст (локально или в облаке)."""

from __future__ import annotations

import asyncio
import logging
import shutil
import time
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from config import (
    ACCESS_PASSWORD,
    DEPLOY_MODE,
    MAX_UPLOAD_MB,
    PORT,
    WHISPER_MODEL,
)
from services.cleanup import cleanup_old_files
from services.media_types import ALL_MEDIA_EXTENSIONS, guess_extension, media_kind
from services.video_processor import VideoDocumentProcessor, save_job_meta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
OUTPUT_DIR = APP_DIR / "output"
UPLOAD_DIR = APP_DIR / "uploads"

OUTPUT_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(
    title="Видео → Документ",
    version="2.0.0",
    docs_url="/docs" if DEPLOY_MODE != "cloud" else None,
    redoc_url=None,
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

jobs: dict[str, dict] = {}
job_created_at: dict[str, float] = {}


def _check_auth(request: Request) -> None:
    if not ACCESS_PASSWORD:
        return
    auth = request.headers.get("authorization", "")
    if auth.startswith("Bearer ") and auth[7:] == ACCESS_PASSWORD:
        return
    token = request.headers.get("x-access-token", "")
    if token == ACCESS_PASSWORD:
        return
    raise HTTPException(401, "Нужен пароль доступа")


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path.startswith("/static"):
            return await call_next(request)
        if path in ("/", "/api/health", "/api/info", "/api/auth/check"):
            return await call_next(request)
        if path == "/api/auth/login" and request.method == "POST":
            return await call_next(request)
        if ACCESS_PASSWORD:
            try:
                _check_auth(request)
            except HTTPException as exc:
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": exc.detail},
                )
        return await call_next(request)


app.add_middleware(AuthMiddleware)


def _cleanup_job(job_dir: Path) -> None:
    if job_dir.exists():
        shutil.rmtree(job_dir, ignore_errors=True)


async def _periodic_cleanup() -> None:
    while True:
        await asyncio.sleep(600)
        n = cleanup_old_files(UPLOAD_DIR, OUTPUT_DIR)
        if n:
            logger.info("cleanup: removed %s items", n)


@app.on_event("startup")
async def startup() -> None:
    if DEPLOY_MODE == "cloud" and not ACCESS_PASSWORD:
        logger.warning(
            "ACCESS_PASSWORD не задан! Задайте пароль в переменных окружения."
        )
    asyncio.create_task(_periodic_cleanup())


@app.get("/api/health")
async def health():
    return {"status": "ok", "mode": DEPLOY_MODE}


@app.get("/api/info")
async def app_info():
    return {
        "mode": DEPLOY_MODE,
        "auth_required": bool(ACCESS_PASSWORD),
        "max_upload_mb": MAX_UPLOAD_MB,
        "cloud": DEPLOY_MODE == "cloud",
    }


@app.post("/api/auth/login")
async def auth_login(body: dict):
    password = (body.get("password") or "").strip()
    if not ACCESS_PASSWORD:
        return {"ok": True, "message": "Пароль не требуется"}
    if password != ACCESS_PASSWORD:
        raise HTTPException(401, "Неверный пароль")
    return {"ok": True}


@app.get("/api/auth/check")
async def auth_check(request: Request):
    if not ACCESS_PASSWORD:
        return {"ok": True}
    try:
        _check_auth(request)
        return {"ok": True}
    except HTTPException:
        raise HTTPException(401, "Требуется вход")


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.post("/api/process")
async def process_video(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    _check_auth(request)

    ext = guess_extension(file.filename, file.content_type)
    if ext not in ALL_MEDIA_EXTENSIONS:
        raise HTTPException(
            400,
            "Неподдерживаемый формат. Нужно видео или фото (JPG, PNG, HEIC, MP4, MOV…).",
        )
    kind = media_kind(ext)

    job_id = str(uuid.uuid4())
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True)
    upload_path = UPLOAD_DIR / f"{job_id}{ext}"

    content = await file.read()
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    if len(content) > max_bytes:
        _cleanup_job(job_dir)
        raise HTTPException(400, f"Файл больше {MAX_UPLOAD_MB} МБ")

    upload_path.write_bytes(content)
    msg = (
        "Фото принято, восстановление документа..."
        if kind == "image"
        else "Видео принято, восстановление документа..."
    )
    jobs[job_id] = {
        "status": "processing",
        "progress": 0,
        "message": msg,
        "error": None,
        "media_kind": kind,
    }
    job_created_at[job_id] = time.time()

    background_tasks.add_task(_run_processing, job_id, upload_path, job_dir, kind)
    return {"job_id": job_id}


def _run_processing(job_id: str, source_path: Path, job_dir: Path, kind: str) -> None:
    try:

        def on_progress(pct: int, msg: str) -> None:
            jobs[job_id] = {
                "status": "processing",
                "progress": pct,
                "message": msg,
                "error": None,
            }

        processor = VideoDocumentProcessor(whisper_model=WHISPER_MODEL)
        result = processor.process(source_path, job_dir, on_progress=on_progress)
        save_job_meta(job_dir, result)
        jobs[job_id] = {
            "status": "done",
            "progress": 100,
            "message": "Готово",
            "error": None,
            "pages_count": result.pages_count,
            "text_length": result.text_length,
        }
    except Exception as exc:
        logger.exception("job %s failed", job_id)
        jobs[job_id] = {
            "status": "error",
            "progress": 0,
            "message": "Ошибка обработки",
            "error": str(exc),
        }
    finally:
        if source_path.exists():
            source_path.unlink(missing_ok=True)


@app.get("/api/status/{job_id}")
async def job_status(job_id: str, request: Request):
    _check_auth(request)
    if job_id not in jobs:
        raise HTTPException(404, "Задача не найдена")
    return jobs[job_id]


@app.get("/api/download/{job_id}/{kind}")
async def download(job_id: str, kind: str, request: Request):
    _check_auth(request)
    if kind not in ("pdf", "txt", "pages"):
        raise HTTPException(400, "Доступно: pdf, txt, pages")
    job = jobs.get(job_id)
    if not job or job.get("status") != "done":
        raise HTTPException(404, "Файл ещё не готов")

    job_dir = OUTPUT_DIR / job_id
    names = {"pdf": "document.pdf", "txt": "document.txt", "pages": "pages.zip"}
    filename = names[kind]
    path = job_dir / filename
    if not path.exists():
        raise HTTPException(404, "Файл не найден")

    media_map = {
        "pdf": "application/pdf",
        "txt": "text/plain; charset=utf-8",
        "pages": "application/zip",
    }
    return FileResponse(path, media_type=media_map[kind], filename=filename)


if __name__ == "__main__":
    import uvicorn

    from config import HOST

    print()
    if DEPLOY_MODE == "cloud":
        print("  Режим: ОБЛАКО (мобильный интернет)")
        print("  PORT=%s  Задайте ACCESS_PASSWORD в окружении." % PORT)
    else:
        print("  Режим: локальный  http://127.0.0.1:%s" % PORT)
    print()
    uvicorn.run("app:app", host=HOST, port=PORT, reload=DEPLOY_MODE != "cloud")
