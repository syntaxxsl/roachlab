"""Kanal yönetimi uçları."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Channel
from ..schemas import ChannelCreate, ChannelUpdate
from ..security import get_current_user
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/channels", tags=["channels"])


@router.get("")
async def list_channels(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    channels = (await db.execute(select(Channel).order_by(Channel.id))).scalars().all()
    return rows(list(channels))


@router.post("")
async def create_channel(payload: ChannelCreate, db: AsyncSession = Depends(get_db)):
    channel = Channel(**payload.model_dump())
    db.add(channel)
    await db.flush()
    await log_action(db, "channel.create", "channel", channel.id, {"name": channel.name})
    await db.commit()
    await db.refresh(channel)
    await bus.publish("channel.created", {"channel_id": channel.id, "name": channel.name})
    return row(channel)


@router.patch("/{channel_id}")
async def update_channel(channel_id: int, payload: ChannelUpdate, db: AsyncSession = Depends(get_db)):
    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(404, "Kanal bulunamadı")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(channel, key, value)
    await log_action(db, "channel.update", "channel", channel_id, payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(channel)
    await bus.publish("channel.updated", {"channel_id": channel.id})
    return row(channel)


@router.delete("/{channel_id}")
async def delete_channel(channel_id: int, db: AsyncSession = Depends(get_db)):
    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(404, "Kanal bulunamadı")
    await log_action(db, "channel.delete", "channel", channel_id, {"name": channel.name})
    await db.delete(channel)
    await db.commit()
    await bus.publish("channel.deleted", {"channel_id": channel_id})
    return {"ok": True}
