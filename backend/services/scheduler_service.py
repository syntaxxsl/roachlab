"""Dayanıklı görev kuyruğu + APScheduler.

- Otomatik yayınları işler, exponential backoff (1dk → 5dk → 15dk) uygular.
- 3 başarısız denemeden sonra dead-letter'a alır.
- Yayınlanan videolar için canlı metrik simülasyonu üretir.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import SessionLocal
from ..models import (
    Channel,
    ScheduleQueueItem,
    Script,
    TikTokMetric,
    Video,
    utcnow,
)
from . import compliance_service, guard_service, tiktok_service, telegram_service
from .audit import log_action
from .event_bus import bus

BACKOFF_MINUTES = [1, 5, 15]
scheduler = AsyncIOScheduler(timezone="UTC")
_rng = random.Random()


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


async def _next_retry(item: ScheduleQueueItem, db: AsyncSession, error: str) -> None:
    item.retry_count += 1
    item.last_error = error[:600]
    if item.retry_count >= item.max_retries:
        item.status = "dead_letter"
        item.next_retry_at = None
        video = await db.get(Video, item.video_id) if item.video_id else None
        await telegram_service.notify_dead_letter(video.title if video else f"#{item.id}", error)
        await bus.publish("publish.dead_letter", {"schedule_id": item.id, "error": error[:200]})
    else:
        delay = BACKOFF_MINUTES[min(item.retry_count - 1, len(BACKOFF_MINUTES) - 1)]
        item.next_retry_at = datetime.now(timezone.utc) + timedelta(minutes=delay)
        item.status = "queued"
        await bus.publish(
            "publish.retry",
            {"schedule_id": item.id, "retry": item.retry_count, "next_in_min": delay, "error": error[:200]},
        )
    await db.commit()


async def publish_item(db: AsyncSession, item: ScheduleQueueItem) -> dict[str, Any]:
    # Acil durdurma: hiçbir otomatik TikTok yayını yapılmaz, kuyruk dokunulmadan bekler.
    if guard_service.kill_switch_cached():
        return {"ok": False, "error": "kill_switch"}
    video = await db.get(Video, item.video_id) if item.video_id else None
    if not video:
        await _next_retry(item, db, "Video bulunamadı (silinmiş olabilir).")
        return {"ok": False, "error": "video_missing"}
    if video.production_status != "ready" and not video.is_compilation_60s:
        await _next_retry(item, db, f"Video hazır değil: {video.production_status}")
        return {"ok": False, "error": "video_not_ready"}

    channel = await db.get(Channel, item.channel_id) if item.channel_id else None
    if channel and channel.status == "paused":
        await _next_retry(item, db, "Kanal duraklatılmış.")
        return {"ok": False, "error": "channel_paused"}

    if channel:
        today_start = datetime.now(timezone.utc) - timedelta(hours=24)
        published_today = (
            await db.execute(
                select(func.count(ScheduleQueueItem.id)).where(
                    ScheduleQueueItem.channel_id == channel.id,
                    ScheduleQueueItem.status == "published",
                    ScheduleQueueItem.updated_at >= today_start,
                )
            )
        ).scalar_one()
        if published_today >= channel.daily_limit:
            item.scheduled_for = datetime.now(timezone.utc) + timedelta(hours=6)
            item.last_error = f"Günlük limit ({channel.daily_limit}) dolu; sonraki slota ertelendi."
            item.status = "queued"
            await db.commit()
            await bus.publish("publish.throttled", {"schedule_id": item.id, "channel": channel.name})
            return {"ok": False, "error": "daily_limit"}

    item.status = "uploading"
    item.last_error = None
    await db.commit()
    await bus.publish("publish.uploading", {"schedule_id": item.id, "video_id": video.id, "title": video.title})

    result = await tiktok_service.publish_video(
        {
            "title": video.title,
            "video_url": video.file_or_preview_url or "",
            "duration_sec": video.duration_sec,
            "privacy_level": "SELF_ONLY" if settings.app_env != "production" else "PUBLIC_TO_EVERYONE",
        }
    )
    if not result.get("ok"):
        await _next_retry(item, db, str(result.get("error", "TikTok yükleme hatası")))
        return {"ok": False, "error": result.get("error")}

    now = datetime.now(timezone.utc)
    item.status = "published"
    item.next_retry_at = None
    item.last_error = None
    video.production_status = "published"
    video.published_at = now
    video.tiktok_publish_id = result.get("publish_id")
    video.tiktok_video_url = result.get("video_url")
    db.add(
        TikTokMetric(
            video_id=video.id,
            snapshot_window="live_sync",
            views=0,
            likes=0,
            comments=0,
            shares=0,
            saves=0,
            completion_rate=0.0,
            loop_rate=0.0,
            retention_drop_second=float(min(8, video.duration_sec * 0.55)),
            momentum_score=0.0,
            is_winner_candidate=False,
            estimated_revenue_usd=0.0,
        )
    )
    await log_action(db, "schedule.publish", "schedule", item.id, {"title": video.title, "provider": result.get("provider")})
    await db.commit()
    await bus.publish(
        "publish.success",
        {
            "schedule_id": item.id,
            "video_id": video.id,
            "title": video.title,
            "url": video.tiktok_video_url,
            "provider": result.get("provider"),
        },
    )
    return {"ok": True, "publish_id": video.tiktok_publish_id, "url": video.tiktok_video_url}


async def process_publish_queue() -> None:
    now = datetime.now(timezone.utc)
    async with SessionLocal() as db:
        items = (
            await db.execute(
                select(ScheduleQueueItem)
                .where(
                    ScheduleQueueItem.status == "queued",
                    ScheduleQueueItem.publish_mode == "auto",
                    (ScheduleQueueItem.next_retry_at.is_(None)) | (ScheduleQueueItem.next_retry_at <= now),
                    (ScheduleQueueItem.scheduled_for.is_(None)) | (ScheduleQueueItem.scheduled_for <= now),
                )
                .order_by(ScheduleQueueItem.priority_order, ScheduleQueueItem.scheduled_for)
                .limit(4)
            )
        ).scalars().all()
        for item in items:
            await publish_item(db, item)


async def sync_metrics() -> None:
    if not settings.simulation_mode:
        # Gerçek metrikler yalnızca TikTok API entegrasyonu ile gelir;
        # simulation_mode kapalıysa sahte veri üretilmez.
        return
    async with SessionLocal() as db:
        videos = (
            await db.execute(
                select(Video)
                .where(Video.production_status == "published")
                .order_by(Video.published_at.desc())
                .limit(24)
            )
        ).scalars().all()
        updated = 0
        for video in videos:
            metrics = (
                await db.execute(
                    select(TikTokMetric)
                    .where(TikTokMetric.video_id == video.id)
                    .order_by(TikTokMetric.recorded_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            base_views = metrics.views if metrics else _rng.randint(400, 5400)
            growth = _rng.randint(int(40 + base_views * 0.012), int(140 + base_views * 0.055))
            views = base_views + growth
            likes = (metrics.likes if metrics else int(views * 0.08)) + _rng.randint(2, 28)
            comments = (metrics.comments if metrics else int(views * 0.008)) + _rng.randint(0, 4)
            shares = (metrics.shares if metrics else int(views * 0.004)) + _rng.randint(0, 3)
            published = _aware(video.published_at) or utcnow()
            age_hours = max(0.05, (datetime.now(timezone.utc) - published).total_seconds() / 3600)
            momentum = round((views / max(1, age_hours * 900)), 2)
            completion = round(min(96.0, _rng.uniform(48, 82) + min(10, age_hours)), 1)
            loop_rate = round(min(88.0, completion * _rng.uniform(0.55, 0.9)), 1)
            metric = TikTokMetric(
                video_id=video.id,
                snapshot_window="live_sync",
                views=views,
                likes=likes,
                comments=comments,
                shares=shares,
                saves=max(0, int(likes * 0.18)),
                completion_rate=completion,
                loop_rate=loop_rate,
                retention_drop_second=round(_rng.uniform(2.5, max(3.0, video.duration_sec - 2)), 1),
                momentum_score=momentum,
                is_winner_candidate=momentum >= 2.0,
                estimated_revenue_usd=round(views / 1000 * _rng.uniform(0.02, 0.055), 4),
                recorded_at=datetime.now(timezone.utc),
            )
            db.add(metric)
            updated += 1
        await db.commit()

        # eski live_sync kayıtlarını sınırla (şişmeyi önle)
        for video in videos[:10]:
            ids = (
                await db.execute(
                    select(TikTokMetric.id)
                    .where(TikTokMetric.video_id == video.id, TikTokMetric.snapshot_window == "live_sync")
                    .order_by(TikTokMetric.recorded_at.desc())
                )
            ).scalars().all()
            for stale_id in ids[12:]:
                stale = await db.get(TikTokMetric, stale_id)
                if stale:
                    await db.delete(stale)
        await db.commit()

        channels = (await db.execute(select(Channel))).scalars().all()
        for channel in channels:
            views_series = (
                await db.execute(
                    select(TikTokMetric.views)
                    .join(Video, Video.id == TikTokMetric.video_id)
                    .where(Video.channel_id == channel.id, TikTokMetric.snapshot_window == "live_sync")
                    .order_by(TikTokMetric.recorded_at.desc())
                    .limit(5)
                )
            ).scalars().all()
            risk, warning = compliance_service.shadowban_risk(list(reversed(views_series)), channel.shadowban_risk_score)
            channel.shadowban_risk_score = risk
        await db.commit()
    if updated:
        await bus.publish("metrics.synced", {"videos": updated})


async def _guard_blocks_jobs() -> bool:
    """Kill switch bayrağını tazeler; aktifse zamanlanmış işler durur."""
    try:
        async with SessionLocal() as db:
            return await guard_service.kill_switch_active(db)
    except Exception as exc:  # pragma: no cover
        await bus.publish("scheduler.error", {"error": f"kill_switch_check: {exc}"[:300]})
        return guard_service.kill_switch_cached()


async def run_scheduler_tick() -> None:
    if await _guard_blocks_jobs():
        return
    try:
        await process_publish_queue()
    except Exception as exc:  # pragma: no cover
        await bus.publish("scheduler.error", {"error": str(exc)[:300]})


async def run_metrics_tick() -> None:
    if await _guard_blocks_jobs():
        return
    try:
        await sync_metrics()
    except Exception as exc:  # pragma: no cover
        await bus.publish("metrics.error", {"error": str(exc)[:300]})


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        run_scheduler_tick,
        "interval",
        seconds=20,
        id="publish_queue",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
        next_run_time=datetime.now(timezone.utc) + timedelta(seconds=20),
    )
    scheduler.add_job(
        run_metrics_tick,
        "interval",
        seconds=60,
        id="metrics_sync",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
        next_run_time=datetime.now(timezone.utc) + timedelta(seconds=60),
    )
    scheduler.start()


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
