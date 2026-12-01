"""Sistem ayarları, audit log, yedekleme, seed/reset ve Telegram köprüsü uçları."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models import (
    AuditLog,
    Channel,
    CharacterBible,
    CommentInsight,
    EnvironmentBible,
    LoreEvent,
    Pattern,
    RadarItem,
    ScheduleQueueItem,
    Script,
    Series,
    SystemSetting,
    TikTokMetric,
    Video,
)
from ..schemas import SeedResetRequest, SettingsUpdate, TelegramTestRequest
from ..services import guard_service, scheduler_service, seed_service, telegram_service
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/settings", tags=["settings"])
MASK = "••••••••"

SECRET_KEYS = {
    "openai_api_key",
    "elevenlabs_api_key",
    "video_api_key",
    "tiktok_access_token",
    "telegram_bot_token",
}


async def _db_size() -> int | None:
    if not settings.is_sqlite:
        return None
    url = settings.resolved_database_url
    path = Path(url.removeprefix("sqlite+aiosqlite:///"))
    if path.exists():
        return path.stat().st_size
    return None


@router.get("")
async def get_settings(db: AsyncSession = Depends(get_db)):
    rows_ = list((await db.execute(select(SystemSetting).order_by(SystemSetting.id))).scalars().all())
    masked = []
    for item in rows_:
        value = item.value or ""
        masked.append(
            {
                **row(item),
                "value": (MASK if value else "") if item.is_secret else value,
                "has_value": bool(value),
            }
        )
    counts = {}
    for model, key in [
        (Channel, "channels"),
        (RadarItem, "radar_items"),
        (CharacterBible, "characters"),
        (EnvironmentBible, "environments"),
        (LoreEvent, "lore_events"),
        (Pattern, "patterns"),
        (Series, "series"),
        (Script, "scripts"),
        (Video, "videos"),
        (ScheduleQueueItem, "schedule_queue"),
        (TikTokMetric, "tiktok_metrics"),
        (CommentInsight, "comment_insights"),
        (AuditLog, "audit_logs"),
    ]:
        counts[key] = (await db.execute(select(func.count()).select_from(model))).scalar_one()
    audit = list((await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(40))).scalars().all())
    jobs = [
        {
            "id": job.id,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
        }
        for job in scheduler_service.scheduler.get_jobs()
    ] if scheduler_service.scheduler.running else []
    return {
        "settings": masked,
        "counts": counts,
        "audit_logs": rows(audit),
        "scheduler": {"running": scheduler_service.scheduler.running, "jobs": jobs},
        "services": {
            "llm": {"mode": "live" if settings.openai_api_key else "simulation", "model": settings.llm_model},
            "tts": {"mode": "live" if settings.elevenlabs_api_key else "simulation", "provider": "elevenlabs"},
            "video": {"mode": "live" if settings.video_api_key else "simulation", "provider": settings.video_provider},
            "tiktok": {"mode": "live" if settings.tiktok_access_token else "simulation"},
            "telegram": {
                "mode": "live" if settings.telegram_bot_token and settings.telegram_chat_id else "simulation"
            },
            "radar": {"mode": "simulation", "provider": "internal"},
        },
        "database": {
            "engine": "postgresql" if not settings.is_sqlite else "sqlite (WAL)",
            "size_bytes": await _db_size(),
            "path": None if not settings.is_sqlite else str(settings.db_path),
        },
        "environment": settings.app_env,
        "version": "2.0.0",
    }


@router.put("")
async def update_settings(payload: SettingsUpdate, db: AsyncSession = Depends(get_db)):
    changed = []
    for key, value in payload.values.items():
        item = (await db.execute(select(SystemSetting).where(SystemSetting.key == key))).scalar_one_or_none()
        if not item:
            item = SystemSetting(key=key, is_secret=key in SECRET_KEYS, label=key)
            db.add(item)
        if item.is_secret and value == MASK:
            continue
        item.value = value
        changed.append(key)
    await log_action(db, "settings.update", "settings", None, {"keys": changed})
    await db.commit()
    # Kill switch buradan da değiştirilebilir; süreç içi bayrağı tazele.
    if guard_service.KILL_SWITCH_KEY in changed:
        await guard_service.kill_switch_active(db)
    await bus.publish("settings.updated", {"keys": changed})
    return {"ok": True, "changed": changed}


@router.get("/backup")
async def download_backup(db: AsyncSession = Depends(get_db)):
    """Aktif SQLite veritabanının tutarlı bir kopyasını .db olarak indirir."""
    if not settings.is_sqlite:
        raise HTTPException(400, "Yedekleme yalnızca SQLite veritabanında desteklenir.")

    db_path = Path(settings.resolved_database_url.removeprefix("sqlite+aiosqlite:///"))
    if not db_path.exists():
        raise HTTPException(404, "Veritabanı dosyası bulunamadı.")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = Path(tempfile.gettempdir()) / f"roachlab-backup-{stamp}.db"
    if target.exists():
        target.unlink()
    try:
        # WAL dahil tutarlı anlık görüntü (tek dosya, -wal/-shm gerekmez).
        source = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            source.execute("VACUUM INTO ?", (str(target),))
        finally:
            source.close()
    except sqlite3.Error:
        # VACUUM INTO desteklenmezse ham kopyaya düş (yalnızca okuma).
        shutil.copy2(db_path, target)

    await log_action(
        db,
        "settings.backup",
        "database",
        None,
        {"file": target.name, "bytes": target.stat().st_size},
    )
    await db.commit()

    return FileResponse(
        target,
        media_type="application/vnd.sqlite3",
        filename=f"roachlab-backup-{stamp}.db",
        background=BackgroundTask(lambda: target.unlink(missing_ok=True)),
    )


@router.get("/audit")
async def audit_logs(limit: int = 100, db: AsyncSession = Depends(get_db)):
    logs = list(
        (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500)))).scalars().all()
    )
    return rows(logs)


@router.post("/telegram/test")
async def telegram_test(payload: TelegramTestRequest, db: AsyncSession = Depends(get_db)):
    result = await telegram_service.send_message(payload.text, with_actions=False)
    await log_action(db, "telegram.test", "telegram", None, {"provider": result.get("provider")})
    await db.commit()
    return result


@router.post("/seed")
async def seed_database(payload: SeedResetRequest, db: AsyncSession = Depends(get_db)):
    if not payload.confirm:
        raise HTTPException(400, "Onay gerekli (confirm=true).")
    if payload.mode == "reset":
        await db.rollback()
        result = await seed_service.reset_all(db)
    else:
        result = await seed_service.seed_all(db, force=True)
    await bus.publish("seed.completed", {"mode": payload.mode, "result": result})
    return {"ok": True, "mode": payload.mode, "result": result}
