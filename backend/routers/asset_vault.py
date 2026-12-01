"""Asset Vault — tekrar kullanılabilir sahne/B-roll/döngü kasası."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import AssetVault
from ..schemas import AssetVaultCreate, AssetVaultUpdate
from .common import row, rows

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.get("")
async def list_assets(kind: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(AssetVault).order_by(AssetVault.created_at.desc())
    if kind:
        query = query.where(AssetVault.kind == kind)
    return rows(list((await db.execute(query)).scalars().all()))


@router.post("")
async def create_asset(payload: AssetVaultCreate, db: AsyncSession = Depends(get_db)):
    item = AssetVault(**payload.model_dump())
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.patch("/{item_id}/reuse")
async def reuse(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(AssetVault, item_id)
    if not item:
        raise HTTPException(404, "Asset bulunamadı")
    item.reuse_count += 1
    item.saved_cost_usd = round(item.saved_cost_usd + 0.05, 4)
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.delete("/{item_id}")
async def delete_asset(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(AssetVault, item_id)
    if not item:
        raise HTTPException(404, "Asset bulunamadı")
    await db.delete(item)
    await db.commit()
    return {"ok": True}
