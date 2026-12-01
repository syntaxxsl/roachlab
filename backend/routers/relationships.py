"""Karakter İlişki Puanı & Sezon Arkı motoru."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import CharacterBible, CharacterRelationship
from ..schemas import RelationshipCreate, RelationshipUpdate
from .common import row, rows

router = APIRouter(prefix="/api/relationships", tags=["relationships"])


def _suggest(trust: float, hostility: float, last_event: str) -> str:
    if hostility >= 7.5 and trust <= 3.0:
        return "İhanet / İntikam bölümü önerilir."
    if trust >= 8.0 and hostility <= 2.0:
        return "Birlikte zafer / Sezon Finali önerilir."
    if hostility >= 5.0:
        return "Gergin ittifak / Sezon ortası kriz önerilir."
    return "İlişki dengede; standart bölüm."


@router.get("")
async def list_relationships(db: AsyncSession = Depends(get_db)):
    items = list((await db.execute(select(CharacterRelationship))).scalars().all())
    chars = {c.id: c.name for c in (await db.execute(select(CharacterBible))).scalars().all()}
    out = []
    for r in items:
        d = row(r)
        d["character_a_name"] = chars.get(r.character_a_id)
        d["character_b_name"] = chars.get(r.character_b_id)
        out.append(d)
    return out


@router.post("")
async def create_relationship(payload: RelationshipCreate, db: AsyncSession = Depends(get_db)):
    item = CharacterRelationship(**payload.model_dump())
    item.season_arc_suggestion = _suggest(item.trust_score, item.hostility_score, item.last_event)
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.patch("/{rel_id}")
async def update_relationship(rel_id: int, payload: RelationshipUpdate, db: AsyncSession = Depends(get_db)):
    item = await db.get(CharacterRelationship, rel_id)
    if not item:
        raise HTTPException(404, "İlişki bulunamadı")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(item, key, value)
    item.season_arc_suggestion = _suggest(item.trust_score, item.hostility_score, item.last_event)
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.delete("/{rel_id}")
async def delete_relationship(rel_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(CharacterRelationship, rel_id)
    if not item:
        raise HTTPException(404, "İlişki bulunamadı")
    await db.delete(item)
    await db.commit()
    return {"ok": True}
