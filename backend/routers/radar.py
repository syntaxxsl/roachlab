"""Radar & Trend Hijack uçları."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import RadarItem
from ..schemas import RadarHijackRequest, RadarItemCreate
from ..services import guard_service, radar_service, studio_service
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/radar", tags=["radar"])


@router.get("")
async def list_radar(status: str | None = None, platform: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(RadarItem).order_by(RadarItem.created_at.desc())
    if status:
        query = query.where(RadarItem.status == status)
    if platform:
        query = query.where(RadarItem.platform == platform)
    items = list((await db.execute(query)).scalars().all())
    return rows(items)


@router.post("/scan")
async def scan(db: AsyncSession = Depends(get_db)):
    items = await radar_service.scan_trends(db, limit=5)
    await log_action(db, "radar.scan", "radar", None, {"new_items": len(items)})
    await db.commit()
    await bus.publish("radar.scanned", {"new_items": len(items)})
    return {"ok": True, "scanned": len(items), "items": rows(items)}


@router.post("")
async def create_manual(payload: RadarItemCreate, db: AsyncSession = Depends(get_db)):
    item = RadarItem(**payload.model_dump(), status="new")
    if item.views and not item.velocity_score:
        item.velocity_score = round(min(9.9, item.views / 1_000_000 + 0.4), 2)
    db.add(item)
    await db.flush()
    await log_action(db, "radar.manual", "radar", item.id, {"caption": item.caption_text[:80]})
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.post("/{item_id}/adapt")
async def adapt(item_id: int, payload: RadarHijackRequest, db: AsyncSession = Depends(get_db)):
    item = await db.get(RadarItem, item_id)
    if not item:
        raise HTTPException(404, "Radar kaydı bulunamadı")
    await guard_service.assert_generation_allowed(
        db, action="radar uyarlaması", estimated_cost_usd=guard_service.SCRIPT_COST_USD
    )
    idea = radar_service.adapt_idea(item)
    script = await studio_service.generate_script(
        db,
        channel_id=payload.channel_id,
        seed_input=idea,
        pattern_slug=item.detected_mechanic or None,
        target_duration_sec=14,
        auto_critic=True,
    )
    item.status = "adapted"
    await log_action(db, "radar.hijack", "radar", item_id, {"script_id": script.id})
    await db.commit()
    await bus.publish("radar.adapted", {"radar_id": item_id, "script_id": script.id, "title": script.title})
    return {"ok": True, "script_id": script.id, "title": script.title, "critic_score": script.critic_score, "idea": idea}


@router.post("/{item_id}/convert")
async def convert(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(RadarItem, item_id)
    if not item:
        raise HTTPException(404, "Radar kaydı bulunamadı")
    pattern = await radar_service.convert_to_pattern(db, item)
    await log_action(db, "radar.convert", "pattern", pattern.id if pattern else None, {"radar_id": item_id})
    await db.commit()
    await bus.publish("radar.converted", {"radar_id": item_id, "pattern": pattern.slug if pattern else None})
    return {"ok": True, "pattern": row(pattern) if pattern else None}


@router.patch("/{item_id}")
async def update(item_id: int, status: str, db: AsyncSession = Depends(get_db)):
    item = await db.get(RadarItem, item_id)
    if not item:
        raise HTTPException(404, "Radar kaydı bulunamadı")
    item.status = status
    await db.commit()
    return row(item)


@router.delete("/{item_id}")
async def delete(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(RadarItem, item_id)
    if not item:
        raise HTTPException(404, "Radar kaydı bulunamadı")
    await db.delete(item)
    await log_action(db, "radar.delete", "radar", item_id, {})
    await db.commit()
    return {"ok": True}
