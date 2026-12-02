"""RoachLab v2 — tek sunucu giriş noktası.

FastAPI API uçlarını ve derlenmiş frontend/dist statik dosyalarını aynı porttan
servis eder. Çalıştırma:  python3 backend/server.py
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI, Request, Response  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.middleware.gzip import GZipMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from sqlalchemy import text  # noqa: E402

from backend import pwa_icons  # noqa: E402
from backend.config import FRONTEND_DIST, settings  # noqa: E402
from backend.database import SessionLocal, init_db  # noqa: E402
from backend.routers import (  # noqa: E402
    analytics,
    art,
    asset_vault,
    auth,
    channels,
    dashboard,
    events,
    guard,
    public,
    radar,
    relationships,
    schedule,
    scripts,
    settings as settings_router,
    universe,
    v3,
    videos,
)
from backend.security import JWTAuthMiddleware  # noqa: E402
from backend.services import guard_service, scheduler_service, seed_service  # noqa: E402
from backend.services.event_bus import bus  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("LIFESPAN: starting", flush=True)

    # 1) Veritabanı tabloları + migration (zaten içi try-except'li)
    try:
        await init_db()
        print("LIFESPAN: db init OK", flush=True)
    except Exception as e:
        print(f"LIFESPAN: db init hatası (devam): {type(e).__name__}: {e}", flush=True)

    # 2) Kill-switch / guard varsayılanları
    try:
        async with SessionLocal() as db:
            await guard_service.ensure_defaults(db)
        print("LIFESPAN: guard OK", flush=True)
    except Exception as e:
        print(f"LIFESPAN: guard hatası (devam): {type(e).__name__}: {e}", flush=True)

    # 3) Seed verileri (isteğe bağlı)
    if settings.purge_seed_on_start:
        try:
            async with SessionLocal() as db:
                await seed_service.purge_simulation_data(db)
            print("LIFESPAN: purge OK", flush=True)
        except Exception as e:
            print(f"LIFESPAN: purge hatası (devam): {type(e).__name__}: {e}", flush=True)

    if settings.seed_on_start:
        try:
            async with SessionLocal() as db:
                result = await seed_service.seed_all(db, force=False)
                if "skipped" not in result:
                    await bus.publish("seed.completed", {"mode": "startup", "result": result})
            print("LIFESPAN: seed OK", flush=True)
        except Exception as e:
            print(f"LIFESPAN: seed hatası (devam): {type(e).__name__}: {e}", flush=True)

    # 4) Zamanlayıcı
    try:
        scheduler_service.start_scheduler()
        print("LIFESPAN: scheduler OK", flush=True)
    except Exception as e:
        print(f"LIFESPAN: scheduler hatası (devam): {type(e).__name__}: {e}", flush=True)

    # 5) Ready eventi
    try:
        await bus.publish("server.ready", {"port": settings.port})
        print("LIFESPAN: ready", flush=True)
    except Exception as e:
        print(f"LIFESPAN: ready eventi hatası (devam): {type(e).__name__}: {e}", flush=True)

    yield

    # Kapanış
    try:
        scheduler_service.shutdown_scheduler()
    except Exception:
        pass


app = FastAPI(
    title="RoachLab v3 (Ultimate Studio)",
    description="Böcek/mini-dünya komedi içerik fabrikası — FastAPI + React",
    version="2.0.0",
    lifespan=lifespan,
)

# Kimlik doğrulama en içte çalışır; CORS en dışta kalır (401 yanıtları da CORS başlığı taşır).
app.add_middleware(JWTAuthMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

for module in (
    auth,
    guard,
    dashboard,
    channels,
    radar,
    universe,
    scripts,
    videos,
    schedule,
    analytics,
    settings_router,
    events,
    art,
    public,
    asset_vault,
    relationships,
    v3,
):
    app.include_router(module.router)


@app.get("/api/health")
async def health():
    try:
        async with SessionLocal() as db:
            await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "ok": db_ok,
        "app": settings.app_name,
        "version": "3.0.0",
        "environment": settings.app_env,
        "database": "postgresql" if not settings.is_sqlite else "sqlite-wal",
        "simulation_mode": settings.simulation_mode,
        "auth_required": True,
        "scheduler_running": scheduler_service.scheduler.running,
        "frontend_built": (FRONTEND_DIST / "index.html").exists(),
    }


@app.get("/api/meta")
async def meta():
    return {
        "app": settings.app_name,
        "version": "2.0.0",
        "host": settings.host,
        "port": settings.port,
        "scheduler_jobs": [j.id for j in scheduler_service.scheduler.get_jobs()]
        if scheduler_service.scheduler.running
        else [],
        "services": {
            "llm": "live" if settings.openai_api_key else "simulation",
            "video": "live" if settings.video_api_key else "simulation",
            "tts": "live (edge-tts)" if not settings.elevenlabs_api_key else "live (elevenlabs)",
            "tiktok": "live" if settings.tiktok_access_token else "simulation",
            "telegram": "live" if settings.telegram_bot_token else "simulation",
        },
    }


# ---------------------------------------------------------------- statik frontend
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

# Üretilen medya (TTS sesleri, klip yüklemeleri, render çıktıları) servisi
# Render persistent diski /var/data, yerelde fallback data/media.
import os as _os  # noqa: E402
_MEDIA_ROOT = Path(_os.getenv("MEDIA_ROOT", "") or str(settings.db_path.parent / "media"))
try:
    _MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
except OSError:
    pass
if _MEDIA_ROOT.exists():
    app.mount("/media", StaticFiles(directory=_MEDIA_ROOT), name="media")


@app.get("/icons/{filename}", include_in_schema=False)
async def pwa_icon(filename: str):
    """PWA ikonları: depoda ikili dosya tutmadan üretilir (bellekte önbellekli)."""
    data = pwa_icons.icon_png(filename)
    if data is not None:
        return Response(
            content=data,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )
    # Üretilmeyen dosyalar (örn. icon.svg) derleme çıktısından servis edilir.
    candidate = FRONTEND_DIST / "icons" / Path(filename).name
    if candidate.is_file():
        return FileResponse(candidate)
    return JSONResponse({"detail": "Not Found"}, status_code=404)


@app.get("/", include_in_schema=False)
async def index():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse(
        {
            "app": "RoachLab v3 (Ultimate Studio)",
            "message": "Frontend henüz derlenmedi. `cd frontend && npm install && npm run build` çalıştırın.",
            "api_docs": "/docs",
            "health": "/api/health",
        }
    )


@app.get("/{full_path:path}", include_in_schema=False)
async def spa_fallback(full_path: str, request: Request):
    if full_path.startswith("api/"):
        return JSONResponse({"detail": "Not Found"}, status_code=404)
    candidate = FRONTEND_DIST / full_path
    if candidate.is_file():
        return FileResponse(candidate)
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse({"detail": "Frontend build bulunamadı."}, status_code=404)


if __name__ == "__main__":
    import uvicorn

    print(f"🪳  RoachLab v3 başlıyor → http://{settings.host}:{settings.port}", flush=True)
    # Tek süreç: SQLite WAL + APScheduler + SSE tek worker'a bağlıdır.
    # Render WEB_CONCURRENCY=2 verdiğinde uvicorn çoklu worker isteyip
    # (uygulama nesne olarak verildiği için) süreci sonlandırıyordu.
    try:
        uvicorn.run(app, host=settings.host, port=settings.port, log_level="info", workers=1)
    except Exception as e:
        print(f"UVICORN ERROR: {type(e).__name__}: {e}", flush=True)
        raise
