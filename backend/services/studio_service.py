"""Stüdyo orkestrasyonu — senaryo üretimi, eleştirmen döngüsü, video ve kuyruk."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..comedy_data import PATTERNS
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
    utcnow,
)
from . import compliance_service, critic_service, llm_service
from .audit import log_action
from .event_bus import bus
from .video_service import estimate_cost

SLOT_TIMES = [(9, 30), (15, 0), (18, 30)]  # UTC — TRT 12:30 / 18:00 / 21:30
ENGLISH_LINES = [
    "Stay calm. Nothing is going to happen tonight...",
    "Bro, the human is awake. And he is wearing the slipper.",
    "Actually, the fridge is the one watching us.",
    "Perfect plan: get out, grab the crumb, come back. Nobody sees me.",
    "I am not saying anything. Drink your tea.",
    "We are entering dark-mode synchronization.",
    "The plan's second phase: panic.",
    "Wait... was that the slipper?",
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _pick_channel(db: AsyncSession, channel_id: int | None) -> Channel:
    if channel_id:
        channel = await db.get(Channel, channel_id)
        if channel:
            return channel
    channel = (await db.execute(select(Channel).order_by(Channel.id))).scalars().first()
    if not channel:
        raise ValueError("Kanal bulunamadı. Önce bir kanal oluşturun.")
    return channel


async def _pick_pattern(db: AsyncSession, slug: str | None) -> Pattern:
    if slug:
        pattern = (await db.execute(select(Pattern).where(Pattern.slug == slug))).scalar_one_or_none()
        if pattern:
            return pattern
    patterns = (await db.execute(select(Pattern).where(Pattern.is_blacklisted.is_(False)))).scalars().all()
    if not patterns:
        raise ValueError("Kullanılabilir mizah kalıbı yok. Kara listeyi kontrol edin.")
    now = _now()
    eligible = []
    for p in patterns:
        if p.last_used_at is not None:
            last = p.last_used_at
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            if now - last < timedelta(hours=p.cooldown_hours):
                continue
        eligible.append(p)
    pool = eligible or patterns
    weights = [max(0.5, p.weight_score) for p in pool]
    return random.choices(pool, weights=weights, k=1)[0]


async def _pick_environment(db: AsyncSession, environment_id: int | None) -> EnvironmentBible | None:
    if environment_id:
        env = await db.get(EnvironmentBible, environment_id)
        if env:
            return env
    envs = (await db.execute(select(EnvironmentBible).where(EnvironmentBible.is_active.is_(True)))).scalars().all()
    return random.choice(envs) if envs else None


async def _pick_characters(db: AsyncSession, series: Series | None) -> list[CharacterBible | None]:
    chars = (await db.execute(select(CharacterBible).where(CharacterBible.is_active.is_(True)))).scalars().all()
    if not chars:
        return [None, None, None]
    by_role = {c.archetype_role: c for c in chars}
    lead = by_role.get("lead") or chars[0]
    foil = by_role.get("foil") or (chars[1] if len(chars) > 1 else None)
    third = by_role.get("third") or (chars[2] if len(chars) > 2 else None)
    if series and isinstance(series.characters_json, list) and series.characters_json:
        wanted = set()
        for entry in series.characters_json:
            if isinstance(entry, dict) and entry.get("id"):
                wanted.add(entry["id"])
            elif isinstance(entry, int):
                wanted.add(entry)
        selected = [c for c in chars if c.id in wanted]
        if selected:
            lead = next((c for c in selected if c.archetype_role == "lead"), selected[0])
            others = [c for c in selected if c.id != lead.id]
            foil = others[0] if others else foil
            third = others[1] if len(others) > 1 else third
    return [lead, foil, third]


def next_slot_dates(count: int, start_days_ahead: int = 1, daily_limit: int = 6) -> list[datetime]:
    now = _now()
    slots: list[datetime] = []
    day = start_days_ahead
    per_day = min(3, max(1, daily_limit))
    while len(slots) < count:
        for hour, minute in SLOT_TIMES[:per_day]:
            candidate = (now + timedelta(days=day)).replace(hour=hour, minute=minute, second=0, microsecond=0)
            slots.append(candidate)
            if len(slots) >= count:
                break
        day += 1
    return slots


def _anglicize(payload: dict[str, Any]) -> dict[str, Any]:
    payload = {**payload}
    payload["title"] = f"[EN] {payload.get('title', 'RoachLab')}"
    payload["hook_0_2s"] = "This is the most normal kitchen night ever..."
    shots = [dict(s) for s in (payload.get("shots_json") or []) if isinstance(s, dict)]
    for i, shot in enumerate(shots):
        if i == 0:
            shot["dialogue"] = payload["hook_0_2s"]
        else:
            shot["dialogue"] = ENGLISH_LINES[i % len(ENGLISH_LINES)]
        shot["on_screen_text"] = shot["dialogue"] if not str(shot["dialogue"]).startswith("(") else ""
    payload["shots_json"] = shots
    payload["caption_variants_json"] = [
        {"text": "Roaches have meetings too. You just never see them.", "angle": "curiosity"},
        {"text": "Midnight kitchen lore, global edition.", "angle": "series"},
        {"text": "Is the senior roach right? Debate below 👇", "angle": "comment bait"},
    ]
    payload["interactive_poll_question"] = "Senior roach or conspiracy roach?"
    payload["video_prompt_9x16"] = (
        "Vertical 9:16 cinematic macro comedy, anthropomorphic cockroaches in an American midnight kitchen, "
        "cinematic rim light, A24 documentary absurdism, high detail."
    )
    payload["hook_ab_variants_json"] = [
        {"id": "A", "hook": payload["hook_0_2s"], "score": 8.4, "angle": "calm before chaos"},
        {"id": "B", "hook": "The slipper always wins. Or does it?", "score": 8.1, "angle": "reverse"},
        {"id": "C", "hook": "POV: you are the crumb.", "score": 7.8, "angle": "pov"},
    ]
    payload["hook_sharpness_score"] = 8.4
    return payload


async def generate_script(
    db: AsyncSession,
    *,
    channel_id: int | None = None,
    series_id: int | None = None,
    pattern_slug: str | None = None,
    environment_id: int | None = None,
    seed_input: str = "",
    target_duration_sec: int = 14,
    auto_critic: bool = True,
    language_override: str | None = None,
    extra_context: dict[str, Any] | None = None,
) -> Script:
    channel = await _pick_channel(db, channel_id)
    series = None
    if series_id:
        series = await db.get(Series, series_id)
    if series is None:
        series = (
            await db.execute(select(Series).where(Series.channel_id == channel.id).order_by(Series.id))
        ).scalars().first()
        if series is None:
            series = (await db.execute(select(Series).order_by(Series.id))).scalars().first()

    pattern = await _pick_pattern(db, pattern_slug)
    environment = await _pick_environment(db, environment_id)
    lead, foil, third = await _pick_characters(db, series)
    idea = seed_input.strip() or random.choice(__import__("backend.comedy_data", fromlist=["IDEAS"]).IDEAS)

    lore_rows = (
        await db.execute(
            select(LoreEvent)
            .where((LoreEvent.series_id == series.id) if series else LoreEvent.id.isnot(None))
            .order_by(LoreEvent.created_at.desc())
            .limit(3)
        )
    ).scalars().all()
    lore_context = [l.event_summary for l in lore_rows]
    lore_hint = lore_rows[0].event_summary if lore_rows else ""
    if lore_hint and len(lore_hint) > 90:
        lore_hint = lore_hint[:90] + "…"

    context = {
        "seed_input": idea,
        "series_title": series.title if series else "",
        "pattern_slug": pattern.slug,
        "environment_name": environment.name if environment else "Gece Yarısı Mutfak Tezgahı",
        "lead_name": lead.name if lead else "Bıyıklı Huysuz Kıdemli",
        "foil_name": foil.name if foil else "Şaşkın Çömez",
        "third_name": third.name if third else "Gözlüklü Komplocu",
        "lore_context": lore_context,
        "lore_hint": lore_hint,
        "target_duration_sec": target_duration_sec,
        "language": language_override or channel.language,
        **(extra_context or {}),
    }

    await bus.publish(
        "generation.start",
        {"channel": channel.name, "pattern": pattern.name, "idea": idea[:140]},
    )
    payload, source = await llm_service.generate_script_payload(context)
    if language_override == "en":
        payload = _anglicize(payload)
    await bus.publish(
        "generation.script",
        {"title": payload.get("title"), "source": source, "hook": payload.get("hook_0_2s")},
    )

    critic_result = {"score": payload.get("critic_score") or 0, "feedback": "", "needs_revision": False}
    if auto_critic:
        critic_result = critic_service.critique(payload, pattern.weight_score)
        await bus.publish(
            "critic.scored",
            {"title": payload.get("title"), "score": critic_result["score"], "verdict": critic_result["verdict"]},
        )
        attempts = 0
        while critic_result["needs_revision"] and attempts < 2:
            payload = critic_service.revise(payload, critic_result, seed=payload.get("title", "") + str(attempts))
            critic_result = critic_service.critique(payload, pattern.weight_score)
            attempts += 1
            await bus.publish(
                "critic.revised",
                {"title": payload.get("title"), "score": critic_result["score"], "attempt": attempts},
            )
    payload["critic_score"] = critic_result.get("score", 0)
    if auto_critic:
        payload["critic_feedback"] = critic_result.get("feedback", "")

    payload, compliance_meta = compliance_service.scan_payload(payload)
    await bus.publish(
        "compliance.scanned",
        {"title": payload.get("title"), "status": compliance_meta["status"], "issues": len(compliance_meta["issues"])},
    )

    score = float(payload.get("critic_score") or 0)
    status = "critic_approved" if score >= 8.0 else "draft"
    script = Script(
        channel_id=channel.id,
        series_id=series.id if series else None,
        pattern_id=pattern.id,
        environment_id=environment.id if environment else None,
        title=str(payload.get("title") or "Yeni Bölüm"),
        seed_input=idea,
        lead_character_id=lead.id if lead else None,
        foil_character_id=foil.id if foil else None,
        third_character_id=third.id if third else None,
        shots_json=payload.get("shots_json") or [],
        hook_0_2s=str(payload.get("hook_0_2s") or ""),
        hook_ab_variants_json=payload.get("hook_ab_variants_json") or [],
        hook_sharpness_score=float(payload.get("hook_sharpness_score") or 0),
        critic_score=score,
        critic_feedback=str(payload.get("critic_feedback") or ""),
        target_duration_sec=int(payload.get("target_duration_sec") or target_duration_sec),
        words_per_sec_pace=float(payload.get("words_per_sec_pace") or 3.4),
        sfx_timeline_json=payload.get("sfx_timeline_json") or [],
        subtitle_style_json=payload.get("subtitle_style_json") or {},
        caption_variants_json=payload.get("caption_variants_json") or [],
        video_prompt_9x16=str(payload.get("video_prompt_9x16") or ""),
        compliance_status=compliance_meta["status"],
        compliance_notes=compliance_meta["notes"],
        interactive_poll_question=payload.get("interactive_poll_question"),
        status=status,
    )
    db.add(script)
    pattern.usage_count += 1
    pattern.last_used_at = _now()
    if environment:
        environment.usage_count += 1
    for character in (lead, foil, third):
        if character:
            character.usage_count += 1
    if series:
        series.current_episode += 1
        db.add(
            LoreEvent(
                series_id=series.id,
                episode_ref=f"Bölüm {series.current_episode}",
                event_summary=(
                    f"{series.current_episode}. bölümde {lead.name if lead else 'kıdemli'}, "
                    f"'{idea[:90]}' durumunu yaşadı; {pattern.name.lower()} kalıbı kullanıldı."
                ),
                involved_characters_json=[c.id for c in (lead, foil, third) if c],
            )
        )
    if lore_rows:
        lore_rows[0].callback_count += 1
    await db.flush()
    await db.refresh(script)
    await log_action(
        db,
        "script.generate",
        "script",
        script.id,
        {"source": source, "score": score, "pattern": pattern.slug, "compliance": compliance_meta["status"]},
    )
    await db.commit()
    await bus.publish(
        "script.created",
        {"script_id": script.id, "title": script.title, "score": score, "status": script.status},
    )
    return script


async def create_video_for_script(db: AsyncSession, script: Script) -> Video:
    video = Video(
        script_id=script.id,
        channel_id=script.channel_id,
        title=script.title,
        duration_sec=float(script.target_duration_sec or 14),
        production_status="queued",
        render_progress_pct=0,
        provider_used="simulated",
        estimated_cost_usd=estimate_cost(script.target_duration_sec or 14),
    )
    db.add(video)
    await db.flush()
    await db.refresh(video)
    return video


async def schedule_video(
    db: AsyncSession,
    video: Video,
    *,
    channel_id: int | None,
    scheduled_for: datetime | None,
    publish_mode: str = "approval_required",
    slot_label: str = "",
    priority_order: int = 0,
) -> ScheduleQueueItem:
    item = ScheduleQueueItem(
        video_id=video.id,
        channel_id=channel_id or video.channel_id,
        platform="tiktok",
        scheduled_for=scheduled_for or (_now() + timedelta(days=1)),
        slot_label=slot_label or (scheduled_for.strftime("%d %b · %H:%M") if scheduled_for else "Sıradaki"),
        publish_mode=publish_mode,
        priority_order=priority_order,
        status="awaiting_approval" if publish_mode == "approval_required" else "queued",
        max_retries=3,
    )
    db.add(item)
    await db.flush()
    return item


async def batch_generate(
    db: AsyncSession,
    *,
    channel_id: int | None,
    count: int,
    auto_schedule: bool = True,
    start_days_ahead: int = 1,
) -> dict[str, Any]:
    channel = await _pick_channel(db, channel_id)
    series = (
        await db.execute(select(Series).where(Series.channel_id == channel.id).order_by(Series.id))
    ).scalars().first()
    slots = next_slot_dates(count, start_days_ahead, channel.daily_limit)
    mode = "auto" if auto_schedule else "approval_required"
    created: list[dict[str, Any]] = []
    await bus.publish("batch.start", {"count": count, "channel": channel.name})
    for index in range(count):
        script = await generate_script(
            db,
            channel_id=channel.id,
            series_id=series.id if series else None,
            target_duration_sec=14,
            auto_critic=True,
        )
        video = await create_video_for_script(db, script)
        slot = slots[index] if index < len(slots) else None
        item = await schedule_video(
            db,
            video,
            channel_id=channel.id,
            scheduled_for=slot,
            publish_mode=mode,
            slot_label=slot.strftime("%d %b · %H:%M") if slot else "Yedek slot",
            priority_order=index,
        )
        created.append({"script_id": script.id, "video_id": video.id, "schedule_id": item.id, "score": script.critic_score})
        await bus.publish(
            "batch.progress",
            {"done": index + 1, "total": count, "title": script.title, "score": script.critic_score},
        )
    await db.commit()
    await log_action(db, "batch.generate", "channel", channel.id, {"count": count, "mode": mode})
    await db.commit()
    await bus.publish("batch.complete", {"count": count, "channel": channel.name})
    return {"count": len(created), "mode": mode, "items": created, "channel": channel.name}


async def create_winner_variant(
    db: AsyncSession,
    *,
    video_id: int,
    mode: str,
    target_channel_id: int | None = None,
    comment_id: int | None = None,
) -> Script:
    video = await db.get(Video, video_id)
    if not video:
        raise ValueError("Video bulunamadı.")
    source_script = await db.get(Script, video.script_id) if video.script_id else None
    base_idea = source_script.seed_input if source_script else video.title
    extra: dict[str, Any] = {}
    language = None
    if mode == "reply":
        from ..models import CommentInsight

        comment = await db.get(CommentInsight, comment_id) if comment_id else None
        if comment:
            extra["reply_comment"] = comment.comment_text
            extra["reply_author"] = comment.author_handle
            seed_input = (
                f"{comment.author_handle} yorumuna yanıt: \"{comment.comment_text}\". "
                f"Böcek dünyasında geçen, doğrudan bu yoruma cevap veren bir sahne."
            )
        else:
            seed_input = f"İzleyici yorumuna yanıt videosu: {base_idea}"
    elif mode == "localize":
        language = "en"
        seed_input = f"Global audience adaptation of: {base_idea}"
    else:
        seed_input = (
            f"{base_idea} — devam bölümü: kıdemli karakter aynı hatayı bu kez daha büyük ölçekte yapıyor."
        )
    script = await generate_script(
        db,
        channel_id=target_channel_id or video.channel_id,
        seed_input=seed_input,
        language_override=language,
        extra_context=extra,
        auto_critic=True,
    )
    if source_script and mode == "sequel":
        db.add(
            LoreEvent(
                series_id=source_script.series_id,
                episode_ref="Winner devam",
                event_summary=f"'{source_script.title}' videosunun 2x ivmesi üzerine devam bölümü üretildi.",
                involved_characters_json=[],
            )
        )
        await db.commit()
    await log_action(db, f"winner.{mode}", "video", video_id, {"new_script_id": script.id})
    await db.commit()
    await bus.publish("winner.created", {"video_id": video_id, "script_id": script.id, "mode": mode})
    return script
