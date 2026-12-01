"""Herkese açık (salt-okunur) vitrin uçları — /mediakit ve /wiki.

Kimlik doğrulama gerektirmez; asla API anahtarı, maliyet, audit log veya
admin verisi döndürmez.
"""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import (
    CharacterBible,
    CharacterRelationship,
    Channel,
    LoreEvent,
    Series,
    TikTokMetric,
    Video,
)
from fastapi import Depends

router = APIRouter(prefix="/api/public", tags=["public"])


@router.get("/mediakit")
async def mediakit(db: AsyncSession = Depends(get_db)):
    channels = list((await db.execute(select(Channel))).scalars().all())
    videos = list((await db.execute(select(Video))).scalars().all())
    metrics = list((await db.execute(select(TikTokMetric))).scalars().all())
    total_views = sum(m.views for m in metrics)
    avg_completion = (
        round(sum(m.completion_rate for m in metrics) / len(metrics) * 100, 1) if metrics else 0.0
    )
    monthly_reach = total_views  # simülasyon: anlık toplam
    return {
        "brand": "RoachLab",
        "tagline": "Böcek / mini-dünya komedi içerik fabrikası",
        "channels": [
            {"name": c.name, "handle": c.handle, "platform": c.platform, "status": c.status}
            for c in channels
        ],
        "stats": {
            "total_videos": len(videos),
            "total_views": total_views,
            "avg_completion_rate": avg_completion,
            "monthly_reach": monthly_reach,
            "channels": len(channels),
        },
        "contact": "sponsorluk@roachlab.tr",
    }


@router.get("/wiki")
async def wiki(db: AsyncSession = Depends(get_db)):
    characters = list((await db.execute(select(CharacterBible).order_by(CharacterBible.id))).scalars().all())
    relationships = list((await db.execute(select(CharacterRelationship))).scalars().all())
    series = list((await db.execute(select(Series).order_by(Series.id))).scalars().all())
    lore = list((await db.execute(select(LoreEvent).order_by(LoreEvent.created_at.desc()).limit(50))).scalars().all())
    char_map = {c.id: c.name for c in characters}
    rel_out = []
    for r in relationships:
        a = char_map.get(r.character_a_id)
        b = char_map.get(r.character_b_id)
        if not a or not b:
            continue
        rel_out.append(
            {
                "a": a,
                "b": b,
                "trust_score": r.trust_score,
                "hostility_score": r.hostility_score,
                "last_event": r.last_event,
                "season_arc_suggestion": r.season_arc_suggestion,
            }
        )
    return {
        "title": "RoachLab Evreni",
        "characters": [
            {
                "id": c.id,
                "name": c.name,
                "archetype_role": c.archetype_role,
                "tone_style": c.tone_style,
                "catchphrase_style": c.catchphrase_style,
            }
            for c in characters
            if c.is_active
        ],
        "relationships": rel_out,
        "series": [{"id": s.id, "title": s.title, "premise": s.premise, "status": s.status} for s in series],
        "lore": [
            {
                "id": e.id,
                "series_id": e.series_id,
                "episode_ref": e.episode_ref,
                "event_summary": e.event_summary,
                "involved_characters": [char_map.get(cid) for cid in (e.involved_characters_json or []) if char_map.get(cid)],
            }
            for e in lore
        ],
    }
