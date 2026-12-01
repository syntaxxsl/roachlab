"""Video render adaptörü — simülasyon ilerlemesi + SSE yayını."""
from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone

from sqlalchemy import select

from ..config import settings
from ..database import SessionLocal
from ..models import Script, Video
from . import guard_service
from .event_bus import bus

RENDER_STEPS = [
    (6, "Sahne grafiği hazırlanıyor"),
    (18, "Karakter referansları sabitleniyor"),
    (32, "9:16 kareler üretiliyor"),
    (48, "TTS seslendirme birleştiriliyor"),
    (63, "SFX ve zaman çizelgesi hizalanıyor"),
    (76, "Altyazı safe-zone kontrolü"),
    (88, "Renk ve render sıkıştırma"),
    (100, "Hazır — yayına uygun"),
]


def estimate_cost(duration_sec: float, provider: str | None = None) -> float:
    provider = provider or settings.video_provider or "simulated"
    base = {"simulated": 0.012, "runway": 0.06, "veo": 0.09, "kling": 0.05}.get(provider, 0.03)
    return round(base + float(duration_sec) * 0.0042, 4)


async def _set_progress(video_id: int, pct: float, note: str) -> None:
    async with SessionLocal() as db:
        video = await db.get(Video, video_id)
        if not video:
            return
        video.render_progress_pct = pct
        video.production_status = "rendering" if pct < 100 else "ready"
        await db.commit()
        title = video.title
    await bus.publish(
        "render.progress",
        {"video_id": video_id, "title": title, "progress": pct, "note": note},
    )


async def render_video(video_id: int) -> None:
    """Arka planda çalışır; her adımda DB + SSE günceller. Hata olsa bile failed işaretler."""
    try:
        if guard_service.kill_switch_cached():
            async with SessionLocal() as db:
                video = await db.get(Video, video_id)
                if video and video.production_status != "published":
                    video.production_status = "paused"
                    await db.commit()
            return
        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if not video:
                return
            video.production_status = "rendering"
            video.render_progress_pct = 1
            video.provider_used = settings.video_provider if settings.video_api_key else "simulated"
            await db.commit()
            title = video.title
        await bus.publish("render.start", {"video_id": video_id, "title": title})
        for pct, note in RENDER_STEPS:
            await asyncio.sleep(random.uniform(0.35, 0.75))
            if guard_service.kill_switch_cached():
                async with SessionLocal() as db:
                    paused = await db.get(Video, video_id)
                    if paused:
                        paused.production_status = "paused"
                        await db.commit()
                        paused_pct = paused.render_progress_pct
                    else:
                        paused_pct = pct
                await bus.publish(
                    "render.progress",
                    {
                        "video_id": video_id,
                        "title": title,
                        "progress": paused_pct,
                        "note": "Acil durdurma — render duraklatıldı",
                    },
                )
                return
            await _set_progress(video_id, float(pct), note)
        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if video:
                video.production_status = "ready"
                video.render_progress_pct = 100
                video.file_or_preview_url = f"/api/videos/{video.id}/preview"
                video.thumbnail_url = f"/api/videos/{video.id}/preview"
                video.estimated_cost_usd = estimate_cost(video.duration_sec, video.provider_used)
                script = await db.get(Script, video.script_id) if video.script_id else None
                if script:
                    script.status = "ready"
                await db.commit()
                video_title = video.title
        await bus.publish("render.complete", {"video_id": video_id, "title": video_title})
    except Exception as exc:  # pragma: no cover - arka plan güvenliği
        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if video:
                video.production_status = "failed"
                await db.commit()
        await bus.publish("render.failed", {"video_id": video_id, "error": str(exc)})


async def build_compilation(channel_id: int | None, series_id: int | None, video_ids: list[int]) -> Video:
    """5-6 kısa videoyu 60+ saniyelik Creator Rewards derlemesine çevirir."""
    async with SessionLocal() as db:
        query = select(Video).where(Video.production_status == "ready", Video.is_compilation_60s.is_(False))
        if channel_id:
            query = query.where(Video.channel_id == channel_id)
        if video_ids:
            query = query.where(Video.id.in_(video_ids))
        videos = (await db.execute(query.order_by(Video.created_at.desc()).limit(6))).scalars().all()
        if not videos:
            raise ValueError("Derleme için hazır video bulunamadı.")
        if series_id:
            from ..models import Script

            scripts = (
                await db.execute(select(Script.id).where(Script.series_id == series_id))
            ).scalars().all()
            filtered = [v for v in videos if v.script_id in scripts] or videos
            videos = filtered
        total = round(sum(v.duration_sec for v in videos), 1)
        channel = videos[0].channel_id if videos else channel_id
        compilation = Video(
            script_id=None,
            channel_id=channel,
            title=f"Creator Rewards Derlemesi · {len(videos)} bölüm · {int(total)}s",
            duration_sec=max(60.0, total),
            is_compilation_60s=True,
            production_status="rendering",
            render_progress_pct=5,
            provider_used="ffmpeg-compiler",
            estimated_cost_usd=round(sum(v.estimated_cost_usd for v in videos) * 0.4, 4),
        )
        db.add(compilation)
        await db.flush()
        compilation.file_or_preview_url = f"/api/videos/{compilation.id}/preview"
        compilation.thumbnail_url = compilation.file_or_preview_url
        await db.commit()
        await db.refresh(compilation)
        comp_id = compilation.id
        comp_title = compilation.title
    await bus.publish("compilation.start", {"video_id": comp_id, "title": comp_title})
    for pct in (25, 52, 78, 100):
        await asyncio.sleep(0.9)
        async with SessionLocal() as db:
            video = await db.get(Video, comp_id)
            if video:
                video.render_progress_pct = float(pct)
                video.production_status = "ready" if pct == 100 else "rendering"
                await db.commit()
        await bus.publish("render.progress", {"video_id": comp_id, "title": comp_title, "progress": pct})
    await bus.publish("compilation.complete", {"video_id": comp_id, "title": comp_title})
    async with SessionLocal() as db:
        video = await db.get(Video, comp_id)
        if video:
            await db.refresh(video)
        return video
