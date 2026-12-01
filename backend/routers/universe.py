"""Evren, kalıp, karakter, mekan, seri ve lore uçları."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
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
)
from ..schemas import (
    CharacterCreate,
    CharacterUpdate,
    EnvironmentCreate,
    EnvironmentUpdate,
    LoreCreate,
    PatternUpdate,
    SeriesCreate,
    SeriesUpdate,
)
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/universe", tags=["universe"])


@router.get("")
async def get_universe(db: AsyncSession = Depends(get_db)):
    patterns = list((await db.execute(select(Pattern).order_by(Pattern.weight_score.desc()))).scalars().all())
    characters = list((await db.execute(select(CharacterBible).order_by(CharacterBible.id))).scalars().all())
    environments = list((await db.execute(select(EnvironmentBible).order_by(EnvironmentBible.id))).scalars().all())
    series = list((await db.execute(select(Series).order_by(Series.id))).scalars().all())
    lore = list((await db.execute(select(LoreEvent).order_by(LoreEvent.created_at.desc()))).scalars().all())
    channels = list((await db.execute(select(Channel))).scalars().all())
    script_counts = dict(
        (await db.execute(select(Script.series_id, func.count(Script.id)).group_by(Script.series_id))).all()
    )
    lore_counts = dict(
        (await db.execute(select(LoreEvent.series_id, func.count(LoreEvent.id)).group_by(LoreEvent.series_id))).all()
    )
    char_map = {c.id: c.name for c in characters}
    channel_map = {c.id: c.name for c in channels}
    series_out = []
    for s in series:
        series_out.append(
            {
                **row(s),
                "channel_name": channel_map.get(s.channel_id, "—"),
                "script_count": script_counts.get(s.id, 0),
                "lore_count": lore_counts.get(s.id, 0),
                "characters": [
                    char_map.get((entry or {}).get("id"))
                    for entry in (s.characters_json or [])
                    if isinstance(entry, dict) and char_map.get(entry.get("id"))
                ],
            }
        )
    lore_out = []
    for event in lore:
        lore_out.append(
            {
                **row(event),
                "series_title": next((s.title for s in series if s.id == event.series_id), "Genel Evren"),
                "character_names": [
                    char_map.get(cid) for cid in (event.involved_characters_json or []) if char_map.get(cid)
                ],
            }
        )
    return {
        "patterns": rows(patterns),
        "characters": rows(characters),
        "environments": rows(environments),
        "series": series_out,
        "lore": lore_out,
        "stats": {
            "patterns": len(patterns),
            "blacklisted": len([p for p in patterns if p.is_blacklisted]),
            "characters": len(characters),
            "environments": len(environments),
            "series": len(series),
            "lore_events": len(lore),
        },
    }


@router.patch("/patterns/{pattern_id}")
async def update_pattern(pattern_id: int, payload: PatternUpdate, db: AsyncSession = Depends(get_db)):
    pattern = await db.get(Pattern, pattern_id)
    if not pattern:
        raise HTTPException(404, "Kalıp bulunamadı")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(pattern, key, value)
    if data.get("is_blacklisted"):
        pattern.blacklist_reason = pattern.blacklist_reason or "Manuel olarak kara listeye alındı."
    await log_action(db, "pattern.update", "pattern", pattern_id, data)
    await db.commit()
    await db.refresh(pattern)
    await bus.publish("pattern.updated", {"pattern_id": pattern.id, "is_blacklisted": pattern.is_blacklisted})
    return row(pattern)


@router.post("/characters")
async def create_character(payload: CharacterCreate, db: AsyncSession = Depends(get_db)):
    character = CharacterBible(**payload.model_dump())
    db.add(character)
    await db.flush()
    await log_action(db, "character.create", "character", character.id, {"name": character.name})
    await db.commit()
    await db.refresh(character)
    return row(character)


@router.patch("/characters/{character_id}")
async def update_character(character_id: int, payload: CharacterUpdate, db: AsyncSession = Depends(get_db)):
    character = await db.get(CharacterBible, character_id)
    if not character:
        raise HTTPException(404, "Karakter bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(character, key, value)
    await log_action(db, "character.update", "character", character_id, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(character)
    return row(character)


@router.delete("/characters/{character_id}")
async def delete_character(character_id: int, db: AsyncSession = Depends(get_db)):
    character = await db.get(CharacterBible, character_id)
    if not character:
        raise HTTPException(404, "Karakter bulunamadı")
    await db.delete(character)
    await log_action(db, "character.delete", "character", character_id, {})
    await db.commit()
    return {"ok": True}


@router.post("/environments")
async def create_environment(payload: EnvironmentCreate, db: AsyncSession = Depends(get_db)):
    env = EnvironmentBible(**payload.model_dump())
    db.add(env)
    await db.flush()
    await log_action(db, "environment.create", "environment", env.id, {"name": env.name})
    await db.commit()
    await db.refresh(env)
    return row(env)


@router.patch("/environments/{env_id}")
async def update_environment(env_id: int, payload: EnvironmentUpdate, db: AsyncSession = Depends(get_db)):
    env = await db.get(EnvironmentBible, env_id)
    if not env:
        raise HTTPException(404, "Mekan bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(env, key, value)
    await db.commit()
    await db.refresh(env)
    return row(env)


@router.post("/series")
async def create_series(payload: SeriesCreate, db: AsyncSession = Depends(get_db)):
    series = Series(**payload.model_dump())
    db.add(series)
    await db.flush()
    await log_action(db, "series.create", "series", series.id, {"title": series.title})
    await db.commit()
    await db.refresh(series)
    return row(series)


@router.patch("/series/{series_id}")
async def update_series(series_id: int, payload: SeriesUpdate, db: AsyncSession = Depends(get_db)):
    series = await db.get(Series, series_id)
    if not series:
        raise HTTPException(404, "Seri bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(series, key, value)
    await db.commit()
    await db.refresh(series)
    return row(series)


@router.post("/lore")
async def create_lore(payload: LoreCreate, db: AsyncSession = Depends(get_db)):
    event = LoreEvent(**payload.model_dump())
    db.add(event)
    await db.flush()
    await log_action(db, "lore.create", "lore", event.id, {"summary": event.event_summary[:120]})
    await db.commit()
    await db.refresh(event)
    await bus.publish("lore.created", {"lore_id": event.id})
    return row(event)


@router.delete("/lore/{lore_id}")
async def delete_lore(lore_id: int, db: AsyncSession = Depends(get_db)):
    event = await db.get(LoreEvent, lore_id)
    if not event:
        raise HTTPException(404, "Lore kaydı bulunamadı")
    await db.delete(event)
    await db.commit()
    return {"ok": True}
