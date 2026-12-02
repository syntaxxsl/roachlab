"""Pro Senaryo & Storyboard Stüdyosu uçları."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import (
    CharacterBible,
    Channel,
    EnvironmentBible,
    LoreEvent,
    Pattern,
    Script,
    Series,
    Video,
    ScheduleQueueItem,
)
from ..schemas import (
    BatchGenerateRequest,
    ComplianceScanRequest,
    GenerateScriptRequest,
    HookVariantsRequest,
    ScriptUpdate,
)
from ..services import (
    compliance_service,
    critic_service,
    guard_service,
    llm_service,
    studio_service,
    video_service,
)
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/scripts", tags=["scripts"])


async def _maps(db: AsyncSession) -> dict:
    patterns = {p.id: p for p in (await db.execute(select(Pattern))).scalars().all()}
    envs = {e.id: e for e in (await db.execute(select(EnvironmentBible))).scalars().all()}
    chars = {c.id: c for c in (await db.execute(select(CharacterBible))).scalars().all()}
    series = {s.id: s for s in (await db.execute(select(Series))).scalars().all()}
    channels = {c.id: c for c in (await db.execute(select(Channel))).scalars().all()}
    return {"patterns": patterns, "envs": envs, "chars": chars, "series": series, "channels": channels}


def _enrich(script: Script, maps: dict, video_count: int = 0, lore_count: int = 0) -> dict:
    pattern = maps["patterns"].get(script.pattern_id)
    env = maps["envs"].get(script.environment_id)
    lead = maps["chars"].get(script.lead_character_id)
    foil = maps["chars"].get(script.foil_character_id)
    third = maps["chars"].get(script.third_character_id)
    series = maps["series"].get(script.series_id)
    channel = maps["channels"].get(script.channel_id)
    return {
        **row(script),
        "pattern_name": pattern.name if pattern else None,
        "pattern_slug": pattern.slug if pattern else None,
        "environment_name": env.name if env else None,
        "lead_name": lead.name if lead else None,
        "foil_name": foil.name if foil else None,
        "third_name": third.name if third else None,
        "series_title": series.title if series else None,
        "channel_name": channel.name if channel else None,
        "video_count": video_count,
        "lore_count": lore_count,
    }


async def _detail(db: AsyncSession, script: Script) -> dict:
    maps = await _maps(db)
    videos = list((await db.execute(select(Video).where(Video.script_id == script.id))).scalars().all())
    lore = list(
        (
            await db.execute(
                select(LoreEvent).where(LoreEvent.series_id == script.series_id).order_by(LoreEvent.created_at.desc()).limit(8)
            )
        ).scalars().all()
    )
    data = _enrich(script, maps, len(videos), len(lore))
    data["characters"] = [
        row(maps["chars"][cid]) for cid in (script.lead_character_id, script.foil_character_id, script.third_character_id) if cid in maps["chars"]
    ]
    data["pattern"] = row(maps["patterns"].get(script.pattern_id)) if script.pattern_id in maps["patterns"] else None
    data["environment"] = row(maps["envs"].get(script.environment_id)) if script.environment_id in maps["envs"] else None
    data["series"] = row(maps["series"].get(script.series_id)) if script.series_id in maps["series"] else None
    data["lore"] = rows(lore)
    data["videos"] = rows(videos)
    return data


def _payload_from_script(script: Script) -> dict:
    return {
        "title": script.title,
        "hook_0_2s": script.hook_0_2s,
        "hook_ab_variants_json": script.hook_ab_variants_json or [],
        "hook_sharpness_score": script.hook_sharpness_score,
        "shots_json": script.shots_json or [],
        "target_duration_sec": script.target_duration_sec,
        "words_per_sec_pace": script.words_per_sec_pace,
        "sfx_timeline_json": script.sfx_timeline_json or [],
        "subtitle_style_json": script.subtitle_style_json or {},
        "caption_variants_json": script.caption_variants_json or [],
        "video_prompt_9x16": script.video_prompt_9x16,
        "interactive_poll_question": script.interactive_poll_question,
        "critic_score": script.critic_score,
        "critic_feedback": script.critic_feedback,
    }


@router.get("")
async def list_scripts(
    status: str | None = None,
    channel_id: int | None = None,
    series_id: int | None = None,
    search: str | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    query = select(Script).order_by(Script.created_at.desc()).limit(min(limit, 300))
    if status:
        query = query.where(Script.status == status)
    if channel_id:
        query = query.where(Script.channel_id == channel_id)
    if series_id:
        query = query.where(Script.series_id == series_id)
    if search:
        query = query.where(Script.title.ilike(f"%{search}%"))
    scripts = list((await db.execute(query)).scalars().all())
    maps = await _maps(db)
    video_counts = dict(
        (await db.execute(select(Video.script_id, func.count(Video.id)).group_by(Video.script_id))).all()
    )
    return [_enrich(s, maps, video_counts.get(s.id, 0)) for s in scripts]


@router.get("/{script_id}")
async def get_script(script_id: int, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    return await _detail(db, script)


@router.post("/generate")
async def generate(payload: GenerateScriptRequest, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(
        db, action="senaryo üretimi", estimated_cost_usd=guard_service.SCRIPT_COST_USD
    )
    script = await studio_service.generate_script(
        db,
        channel_id=payload.channel_id,
        series_id=payload.series_id,
        pattern_slug=payload.pattern_slug,
        environment_id=payload.environment_id,
        seed_input=payload.seed_input,
        target_duration_sec=payload.target_duration_sec,
        auto_critic=payload.auto_critic,
    )
    return await _detail(db, script)


@router.post("/batch")
async def batch(payload: BatchGenerateRequest, db: AsyncSession = Depends(get_db)):
    count = max(1, min(30, payload.count))
    await guard_service.assert_generation_allowed(
        db,
        action="toplu üretim",
        estimated_cost_usd=count * (guard_service.SCRIPT_COST_USD + video_service.estimate_cost(14)),
    )
    result = await studio_service.batch_generate(
        db,
        channel_id=payload.channel_id,
        count=max(1, min(30, payload.count)),
        auto_schedule=payload.auto_schedule,
        start_days_ahead=payload.start_days_ahead,
    )
    return result


@router.patch("/{script_id}")
async def update_script(script_id: int, payload: ScriptUpdate, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(script, key, value)
    if {"shots_json", "hook_0_2s", "title", "caption_variants_json", "video_prompt_9x16"} & set(data):
        result = compliance_service.scan_text(script.hook_0_2s or "")
        script.compliance_status = result["status"]
        script.compliance_notes = result["notes"]
    await log_action(db, "script.update", "script", script_id, list(data.keys()))
    await db.commit()
    await db.refresh(script)
    await bus.publish("script.updated", {"script_id": script.id, "title": script.title})
    return await _detail(db, script)


@router.post("/{script_id}/critique")
async def critique_script(script_id: int, auto_revise: bool = True, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    payload = _payload_from_script(script)
    pattern = await db.get(Pattern, script.pattern_id) if script.pattern_id else None
    result = critic_service.critique(payload, pattern.weight_score if pattern else 8.0)
    await bus.publish("critic.scored", {"script_id": script_id, "score": result["score"], "verdict": result["verdict"]})
    revised = False
    if result["needs_revision"] and auto_revise:
        payload = critic_service.revise(payload, result, seed=script.title + str(script.id))
        second = critic_service.critique(payload, pattern.weight_score if pattern else 8.0)
        result = second
        revised = True
        script.shots_json = payload.get("shots_json") or script.shots_json
        script.hook_0_2s = payload.get("hook_0_2s") or script.hook_0_2s
        script.hook_ab_variants_json = payload.get("hook_ab_variants_json") or script.hook_ab_variants_json
        script.hook_sharpness_score = float(payload.get("hook_sharpness_score") or script.hook_sharpness_score)
        await bus.publish("critic.revised", {"script_id": script_id, "score": result["score"]})
    script.critic_score = result["score"]
    script.critic_feedback = result["feedback"] + (" (otomatik revize uygulandı)" if revised else "")
    script.status = "critic_approved" if result["score"] >= 8.0 else "draft"
    await log_action(db, "script.critique", "script", script_id, result)
    await db.commit()
    await db.refresh(script)
    return {"script": await _detail(db, script), "critique": result, "revised": revised}


@router.post("/{script_id}/hooks")
async def sharpen(script_id: int, payload: HookVariantsRequest | None = None, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="kanca üretimi", estimated_cost_usd=0.001)
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    pattern = await db.get(Pattern, script.pattern_id) if script.pattern_id else None
    count = payload.count if payload else 3
    hooks = await llm_service.sharpen_hooks(
        {"pattern_slug": pattern.slug if pattern else "ton_kirilmasi"},
        script.hook_0_2s,
        count=max(1, min(5, count)),
    )
    script.hook_ab_variants_json = hooks
    script.hook_sharpness_score = max((h["score"] for h in hooks), default=script.hook_sharpness_score)
    await log_action(db, "script.hooks", "script", script_id, {"count": len(hooks)})
    await db.commit()
    await db.refresh(script)
    await bus.publish("script.hooks", {"script_id": script_id, "count": len(hooks)})
    return {"hooks": hooks, "script": await _detail(db, script)}


@router.post("/{script_id}/hooks/apply")
async def apply_hook(script_id: int, index: int = Query(0, ge=0, le=9), db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    variants = script.hook_ab_variants_json or []
    if not isinstance(variants, list) or index >= len(variants):
        raise HTTPException(400, "Kanca varyantı bulunamadı")
    variant = variants[index]
    hook = str(variant.get("hook", ""))
    shots = [dict(s) for s in (script.shots_json or []) if isinstance(s, dict)]
    if shots:
        shots[0]["dialogue"] = hook
        shots[0]["on_screen_text"] = hook
    script.shots_json = shots
    script.hook_0_2s = hook
    script.hook_sharpness_score = float(variant.get("score") or script.hook_sharpness_score)
    await db.commit()
    await db.refresh(script)
    await bus.publish("script.hook_applied", {"script_id": script_id, "hook": hook})
    return await _detail(db, script)


@router.post("/{script_id}/compliance")
async def scan_compliance(script_id: int, payload: ComplianceScanRequest | None = None, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    text = payload.text if payload and payload.text else "\n".join(
        [script.title, script.hook_0_2s] + [str(s.get("dialogue", "")) for s in (script.shots_json or [])]
    )
    result = compliance_service.scan_text(text)
    script.compliance_status = result["status"]
    script.compliance_notes = result["notes"]
    if payload and payload.text and result["status"] == "censored":
        script.hook_0_2s = result["cleaned_text"]
    await log_action(db, "script.compliance", "script", script_id, {"status": result["status"], "found": len(result["found"])})
    await db.commit()
    await db.refresh(script)
    await bus.publish("compliance.scanned", {"script_id": script_id, "status": result["status"]})
    return {"critique": {"status": result["status"], "notes": result["notes"]}, "found": result["found"], "script": await _detail(db, script)}


@router.post("/{script_id}/produce")
async def produce(
    script_id: int,
    render: bool = True,
    schedule: bool = True,
    publish_mode: str = "approval_required",
    db: AsyncSession = Depends(get_db),
):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    await guard_service.assert_generation_allowed(
        db,
        action="render" if render else "üretim",
        estimated_cost_usd=video_service.estimate_cost(script.target_duration_sec or 14) if render else 0.0,
    )
    video = (
        await db.execute(select(Video).where(Video.script_id == script.id).order_by(Video.id.desc()))
    ).scalars().first()
    if not video:
        video = await studio_service.create_video_for_script(db, script)
    if render and video.production_status not in {"ready", "published", "rendering"}:
        video.production_status = "rendering"
        video.render_progress_pct = 1
        await db.commit()
        asyncio.create_task(video_service.render_video(video.id))
    schedule_item = None
    if schedule:
        existing = (
            await db.execute(
                select(ScheduleQueueItem).where(
                    ScheduleQueueItem.video_id == video.id,
                    ScheduleQueueItem.status.in_(["queued", "awaiting_approval"]),
                )
            )
        ).scalars().first()
        if existing:
            schedule_item = existing
        else:
            channel = await db.get(Channel, script.channel_id) if script.channel_id else None
            daily_limit = channel.daily_limit if channel else 6
            slot = studio_service.next_slot_dates(1, 1, daily_limit)[0]
            schedule_item = await studio_service.schedule_video(
                db,
                video,
                channel_id=script.channel_id,
                scheduled_for=slot,
                publish_mode="auto" if publish_mode == "auto" else "approval_required",
                slot_label=slot.strftime("%d %b · %H:%M"),
            )
    script.status = "ready"
    await log_action(db, "script.produce", "video", video.id, {"script_id": script.id, "render": render, "schedule": schedule})
    await db.commit()
    await db.refresh(video)
    if schedule_item:
        await db.refresh(schedule_item)
    await bus.publish("script.produced", {"script_id": script.id, "video_id": video.id, "title": video.title})
    return {
        "ok": True,
        "video": row(video),
        "schedule": row(schedule_item) if schedule_item else None,
        "message": "Render başlatıldı ve kuyruğa eklendi." if render else "Video kuyruğa eklendi.",
    }


@router.post("/{script_id}/archive")
async def archive(script_id: int, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    script.status = "archived"
    await db.commit()
    await db.refresh(script)
    return row(script)


@router.delete("/{script_id}")
async def delete_script(script_id: int, db: AsyncSession = Depends(get_db)):
    script = await db.get(Script, script_id)
    if not script:
        raise HTTPException(404, "Senaryo bulunamadı")
    await log_action(db, "script.delete", "script", script_id, {"title": script.title})
    await db.delete(script)
    await db.commit()
    return {"ok": True}
