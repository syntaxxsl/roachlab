"""Medya, render, derleme ve yedek havuz uçları."""
from __future__ import annotations

import asyncio
import hashlib
import html
import os
import shutil
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile, File
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models import Channel, Script, TikTokMetric, Video
from ..schemas import CompilationRequest, VideoUpdate
from ..security import decode_access_token
from ..services import guard_service, video_service
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/videos", tags=["videos"])

# ------------------------------------------------------------------ medya klasörleri
_MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", "") or str(settings.db_path.parent / "media"))
CLIPS_DIR = _MEDIA_ROOT / "clips"
OUTPUT_DIR = _MEDIA_ROOT / "output"
VOICE_DIR = _MEDIA_ROOT / "voice"
for _d in (CLIPS_DIR, OUTPUT_DIR, VOICE_DIR):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

_ALLOWED_VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm"}


def _bearer_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


async def get_current_user(request: Request) -> dict[str, Any]:
    token = _bearer_token(request) or request.query_params.get("token")
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Kimlik doğrulama gerekli.")
    return payload

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.get("")
async def list_videos(
    channel_id: int | None = None,
    status: str | None = None,
    backup: bool | None = None,
    compilation: bool | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Video).order_by(Video.created_at.desc())
    if channel_id:
        query = query.where(Video.channel_id == channel_id)
    if status:
        query = query.where(Video.production_status == status)
    if backup is not None:
        query = query.where(Video.is_backup_pool.is_(backup))
    if compilation is not None:
        query = query.where(Video.is_compilation_60s.is_(compilation))
    videos = list((await db.execute(query)).scalars().all())
    channels = {c.id: c for c in (await db.execute(select(Channel))).scalars().all()}
    scripts = {s.id: s for s in (await db.execute(select(Script))).scalars().all()}
    metrics = list(
        (await db.execute(select(TikTokMetric).order_by(TikTokMetric.recorded_at.asc()))).scalars().all()
    )
    latest: dict[int, TikTokMetric] = {}
    for m in metrics:
        if m.video_id:
            latest[m.video_id] = m
    out = []
    for video in videos:
        script = scripts.get(video.script_id)
        metric = latest.get(video.id)
        out.append(
            {
                **row(video),
                "channel_name": channels[video.channel_id].name if video.channel_id in channels else "—",
                "script_title": script.title if script else None,
                "series_id": script.series_id if script else None,
                "views": metric.views if metric else 0,
                "likes": metric.likes if metric else 0,
                "completion_rate": metric.completion_rate if metric else 0,
                "momentum_score": metric.momentum_score if metric else 0,
                "is_winner_candidate": metric.is_winner_candidate if metric else False,
                "estimated_revenue_usd": metric.estimated_revenue_usd if metric else 0,
            }
        )
    return out


@router.get("/{video_id}")
async def get_video(video_id: int, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    script = await db.get(Script, video.script_id) if video.script_id else None
    metrics = list(
        (
            await db.execute(
                select(TikTokMetric).where(TikTokMetric.video_id == video_id).order_by(TikTokMetric.recorded_at.asc())
            )
        ).scalars().all()
    )
    return {**row(video), "script": row(script) if script else None, "metrics": rows(metrics)}


class RenderOptions(BaseModel):
    kinetic: bool = True
    sfx: bool = True


@router.post("/{video_id}/render")
async def render(video_id: int, options: RenderOptions | None = None, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    if video.production_status == "published":
        raise HTTPException(400, "Yayınlanmış video yeniden render edilemez.")
    await guard_service.assert_generation_allowed(
        db, action="render", estimated_cost_usd=video_service.estimate_cost(video.duration_sec)
    )
    video.production_status = "rendering"
    video.render_progress_pct = 1
    video.estimated_cost_usd = video_service.estimate_cost(video.duration_sec)
    await log_action(db, "video.render", "video", video_id, {"title": video.title})
    await db.commit()
    kinetic = options.kinetic if options else True
    sfx = options.sfx if options else True
    asyncio.create_task(video_service.render_video(video_id, kinetic=kinetic, sfx=sfx))
    await bus.publish("video.render_queued", {"video_id": video_id, "title": video.title})
    return {"ok": True, "message": "Render başlatıldı."}


@router.post("/compilation")
async def compilation(payload: CompilationRequest, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="derleme", estimated_cost_usd=0.05)
    try:
        video = await video_service.build_compilation(payload.channel_id, payload.series_id, payload.video_ids)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    await log_action(db, "video.compilation", "video", video.id, {"title": video.title})
    await db.commit()
    return {"ok": True, "video": row(video)}


@router.patch("/{video_id}")
async def update_video(video_id: int, payload: VideoUpdate, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(video, key, value)
    await db.commit()
    await db.refresh(video)
    return row(video)


@router.post("/{video_id}/backup")
async def toggle_backup(video_id: int, value: bool = True, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    video.is_backup_pool = value
    await log_action(db, "video.backup", "video", video_id, {"value": value})
    await db.commit()
    await db.refresh(video)
    await bus.publish("video.updated", {"video_id": video_id, "backup": value})
    return row(video)


@router.get("/{video_id}/preview")
async def preview(video_id: int, request: Request, db: AsyncSession = Depends(get_db), _user: dict = Depends(get_current_user)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    script = await db.get(Script, video.script_id) if video.script_id else None
    title = video.title if video else "RoachLab"
    hook = script.hook_0_2s if script else "Gece yarısı tezgah altında bir şey var."
    lines = textwrap.wrap(title, 26)[:3]
    hook_lines = textwrap.wrap(hook, 34)[:3]
    title_svg = "".join(
        f'<text x="90" y="{1180 + i * 88}" font-family="Inter, Arial, sans-serif" font-size="72" font-weight="800" fill="#F4F4F5">{html.escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    hook_svg = "".join(
        f'<text x="90" y="{1560 + i * 52}" font-family="Inter, Arial, sans-serif" font-size="38" font-weight="600" fill="#A3E635">{html.escape(line)}</text>'
        for i, line in enumerate(hook_lines)
    )
    bars = "".join(
        f'<rect x="{90 + i * 190}" y="1740" width="160" height="12" rx="6" fill="#A3E635" opacity="{0.25 + i * 0.15}"/>'
        for i in range(5)
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="1280" viewBox="0 0 720 1280">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#09090B"/>
      <stop offset="55%" stop-color="#14210F"/>
      <stop offset="100%" stop-color="#09090B"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="30%" r="60%">
      <stop offset="0%" stop-color="#A3E635" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#A3E635" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="720" height="1280" fill="url(#bg)"/>
  <rect width="720" height="1280" fill="url(#glow)"/>
  <g opacity="0.8">
    <ellipse cx="360" cy="700" rx="180" ry="230" fill="#18181B" stroke="#A3E635" stroke-opacity="0.45" stroke-width="3"/>
    <circle cx="300" cy="560" r="34" fill="#A3E635" opacity="0.85"/>
    <circle cx="420" cy="560" r="34" fill="#A3E635" opacity="0.85"/>
    <path d="M260 430 Q290 340 240 300" stroke="#A3E635" stroke-width="9" fill="none" stroke-linecap="round"/>
    <path d="M460 430 Q430 340 480 300" stroke="#A3E635" stroke-width="9" fill="none" stroke-linecap="round"/>
    <ellipse cx="360" cy="650" rx="100" ry="70" fill="#09090B" opacity="0.8"/>
    <path d="M300 860 L280 1010 M420 860 L440 1010" stroke="#A3E635" stroke-width="12" stroke-linecap="round" opacity="0.7"/>
  </g>
  <rect x="90" y="120" width="170" height="40" rx="20" fill="#A3E635"/>
  <text x="110" y="148" font-family="'JetBrains Mono', monospace" font-size="22" font-weight="700" fill="#09090B">ROACHLAB · 9:16</text>
  <text x="560" y="148" font-family="'JetBrains Mono', monospace" font-size="24" fill="#A3E635">{int(video.duration_sec)}s</text>
  {title_svg}
  {hook_svg}
  {bars}
  <text x="90" y="1860" font-family="'JetBrains Mono', monospace" font-size="26" fill="#71717A">TIKTOK SAFE-ZONE POSTER · #{video.id}</text>
  <circle cx="360" cy="2020" r="62" fill="#A3E635"/>
  <path d="M344 1988 L394 2020 L344 2052 Z" fill="#09090B"/>
</svg>"""
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=300"},
    )


@router.post("/upload")
async def upload_clip(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """Kullanıcının dışarıdan ürettiği 9:16 video klipini kaydeder (.mp4/.mov)."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_VIDEO_EXT:
        raise HTTPException(status_code=400, detail="Sadece .mp4/.mov/.m4v/.webm kabul edilir.")
    digest = hashlib.sha1(f"{file.filename}{datetime.now(timezone.utc).isoformat()}".encode()).hexdigest()[:12]
    dest = CLIPS_DIR / f"{digest}{ext}"
    try:
        with dest.open("wb") as out:
            shutil.copyfileobj(file.file, out)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Kayıt hatası: {exc}") from exc
    finally:
        file.file.close()
    return {
        "ok": True,
        "clip_id": digest,
        "filename": file.filename,
        "path": str(dest),
        "url": f"/media/clips/{digest}{ext}",
        "size_bytes": dest.stat().st_size,
    }


@router.get("/{video_id}/prompts")
async def get_prompts(video_id: int, _user: dict = Depends(get_current_user)):
    """Üretilmiş AI 9:16 video promptlarını döndürür (kopyalanabilir)."""
    from ..services.video_service import get_video_prompts

    prompts = await get_video_prompts(video_id)
    return {"video_id": video_id, "prompts": prompts}


@router.delete("/{video_id}")
async def delete_video(video_id: int, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    await log_action(db, "video.delete", "video", video_id, {"title": video.title})
    await db.delete(video)
    await db.commit()
    return {"ok": True}
