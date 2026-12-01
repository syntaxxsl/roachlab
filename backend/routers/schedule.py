"""Üretim hattı (Kanban) ve yayın takvimi uçları."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Channel, ScheduleQueueItem, Script, Video
from ..schemas import ScheduleCreate, ScheduleUpdate
from ..services import guard_service, llm_service, scheduler_service, tiktok_service, telegram_service
from ..services.audit import log_action
from ..services.event_bus import bus
from ..services.studio_service import SLOT_TIMES, next_slot_dates
from .common import row, rows

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


@router.get("")
async def list_schedule(channel_id: int | None = None, db: AsyncSession = Depends(get_db)):
    query = select(ScheduleQueueItem).order_by(ScheduleQueueItem.scheduled_for.asc())
    if channel_id:
        query = query.where(ScheduleQueueItem.channel_id == channel_id)
    items = list((await db.execute(query)).scalars().all())
    videos = {v.id: v for v in (await db.execute(select(Video))).scalars().all()}
    channels = {c.id: c for c in (await db.execute(select(Channel))).scalars().all()}
    scripts = {s.id: s for s in (await db.execute(select(Script))).scalars().all()}
    out = []
    now = datetime.now(timezone.utc)
    for item in items:
        video = videos.get(item.video_id) if item.video_id else None
        script = scripts.get(video.script_id) if video and video.script_id else None
        scheduled = item.scheduled_for
        if scheduled and scheduled.tzinfo is None:
            scheduled = scheduled.replace(tzinfo=timezone.utc)
        out.append(
            {
                **row(item),
                "video_title": video.title if video else "—",
                "duration_sec": video.duration_sec if video else 0,
                "production_status": video.production_status if video else "missing",
                "thumbnail_url": video.thumbnail_url if video else "",
                "channel_name": channels[item.channel_id].name if item.channel_id in channels else "—",
                "script_id": script.id if script else None,
                "critic_score": script.critic_score if script else None,
                "is_backup_pool": video.is_backup_pool if video else False,
                "seconds_until": int((scheduled - now).total_seconds()) if scheduled else None,
            }
        )
    return out


@router.get("/slots")
async def slots(channel_id: int | None = None, db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    planned = []
    items = list((await db.execute(select(ScheduleQueueItem))).scalars().all())
    for day_offset in range(0, 3):
        for hour, minute in SLOT_TIMES:
            slot_dt = (now + timedelta(days=day_offset)).replace(hour=hour, minute=minute, second=0, microsecond=0)
            if slot_dt < now:
                continue
            matching = [
                i
                for i in items
                if i.scheduled_for
                and abs(((i.scheduled_for.replace(tzinfo=timezone.utc) if i.scheduled_for.tzinfo is None else i.scheduled_for) - slot_dt).total_seconds()) < 60
            ]
            planned.append(
                {
                    "scheduled_for": slot_dt.isoformat(),
                    "label": slot_dt.strftime("%d %b · %H:%M"),
                    "filled": len(matching),
                    "status": matching[0].status if matching else "empty",
                }
            )
    return {"slots": planned[:9], "timezone": "UTC (TRT +3)"}


@router.post("")
async def create_item(payload: ScheduleCreate, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, payload.video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    when = payload.scheduled_for
    if not when:
        when = next_slot_dates(1, 1, 6)[0]
    item = ScheduleQueueItem(
        video_id=video.id,
        channel_id=payload.channel_id or video.channel_id,
        platform=payload.platform,
        scheduled_for=when,
        slot_label=payload.slot_label or when.strftime("%d %b · %H:%M"),
        publish_mode=payload.publish_mode,
        priority_order=payload.priority_order,
        status="awaiting_approval" if payload.publish_mode == "approval_required" else "queued",
        max_retries=3,
    )
    db.add(item)
    await db.flush()
    await db.refresh(item)
    await log_action(db, "schedule.create", "schedule", item.id, {"video_id": video.id, "mode": item.publish_mode})
    await db.commit()
    await bus.publish("schedule.created", {"schedule_id": item.id, "title": video.title})
    return row(item)


@router.patch("/{item_id}")
async def update_item(item_id: int, payload: ScheduleUpdate, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    await log_action(db, "schedule.update", "schedule", item_id, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(item)
    await bus.publish("schedule.updated", {"schedule_id": item.id})
    return row(item)


@router.post("/{item_id}/approve")
async def approve(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    if item.status == "published":
        raise HTTPException(400, "Bu video zaten yayınlandı.")
    item.publish_mode = "auto"
    item.scheduled_for = datetime.now(timezone.utc)
    item.status = "queued"
    item.next_retry_at = None
    await db.commit()
    result = await scheduler_service.publish_item(db, item)
    await db.refresh(item)
    if not result.get("ok"):
        raise HTTPException(409, f"Yayın başarısız: {item.last_error or result.get('error')}")
    await telegram_service.send_message(f"✅ Onaylandı ve yayınlandı: <b>{item.slot_label}</b>")
    return {"ok": True, "result": result, "item": row(item)}


@router.post("/{item_id}/retry")
async def retry(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    video = await db.get(Video, item.video_id) if item.video_id else None
    if not video or video.production_status != "ready":
        raise HTTPException(409, "Video hazır değil. Önce Medya sayfasından render başlatın.")
    item.status = "queued"
    item.retry_count = 0
    item.next_retry_at = None
    item.last_error = None
    item.publish_mode = "auto"
    item.scheduled_for = datetime.now(timezone.utc)
    await log_action(db, "schedule.retry", "schedule", item_id, {"video_id": video.id})
    await db.commit()
    result = await scheduler_service.publish_item(db, item)
    await db.refresh(item)
    if not result.get("ok"):
        raise HTTPException(409, f"Yeniden deneme başarısız: {item.last_error or result.get('error')}")
    return {"ok": True, "result": result, "item": row(item)}


@router.post("/{item_id}/cancel")
async def cancel(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    item.status = "cancelled"
    item.next_retry_at = None
    await log_action(db, "schedule.cancel", "schedule", item_id, {})
    await db.commit()
    await bus.publish("schedule.cancelled", {"schedule_id": item.id})
    return row(item)


@router.post("/{item_id}/backup")
async def move_to_backup(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    video = await db.get(Video, item.video_id) if item.video_id else None
    if video:
        video.is_backup_pool = True
    item.status = "cancelled"
    item.last_error = "Yedek havuza taşındı."
    await log_action(db, "schedule.backup", "schedule", item_id, {"video_id": item.video_id})
    await db.commit()
    await bus.publish("schedule.backup", {"schedule_id": item.id})
    return {"ok": True, "message": "Video yedek havuza taşındı."}


@router.post("/{item_id}/change-hook")
async def change_hook(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    video = await db.get(Video, item.video_id) if item.video_id else None
    script = await db.get(Script, video.script_id) if video and video.script_id else None
    if not script:
        raise HTTPException(404, "Videoya bağlı senaryo bulunamadı")
    await guard_service.assert_generation_allowed(db, action="kanca üretimi", estimated_cost_usd=0.001)
    hooks = await llm_service.sharpen_hooks({"pattern_slug": "ton_kirilmasi"}, script.hook_0_2s, 3)
    if hooks:
        hook = hooks[0]["hook"]
        shots = [dict(s) for s in (script.shots_json or []) if isinstance(s, dict)]
        if shots:
            shots[0]["dialogue"] = hook
            shots[0]["on_screen_text"] = hook
        script.shots_json = shots
        script.hook_0_2s = hook
        script.hook_ab_variants_json = hooks
        script.hook_sharpness_score = float(hooks[0]["score"])
        await log_action(db, "schedule.change_hook", "script", script.id, {"hook": hook})
        await db.commit()
        await bus.publish("script.hook_applied", {"script_id": script.id, "hook": hook})
    return {"ok": True, "hooks": hooks, "script_id": script.id}


@router.delete("/{item_id}")
async def delete_item(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(ScheduleQueueItem, item_id)
    if not item:
        raise HTTPException(404, "Kuyruk kaydı bulunamadı")
    await db.delete(item)
    await log_action(db, "schedule.delete", "schedule", item_id, {})
    await db.commit()
    return {"ok": True}
