"""Güvenlik kalkanı uçları — kill switch durumu ve günlük harcama limiti."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..services import guard_service
from ..services.audit import log_action
from ..services.event_bus import bus

router = APIRouter(prefix="/api/guard", tags=["guard"])


class KillSwitchRequest(BaseModel):
    active: bool
    reason: str | None = Field(default=None, max_length=240)


class BudgetRequest(BaseModel):
    daily_budget_cap_usd: float = Field(ge=0, le=10000)


@router.get("/status")
async def status(db: AsyncSession = Depends(get_db)):
    return await guard_service.status(db)


@router.post("/kill-switch")
async def kill_switch(payload: KillSwitchRequest, db: AsyncSession = Depends(get_db)):
    active = await guard_service.set_kill_switch(db, payload.active)
    await log_action(
        db,
        "guard.kill_switch",
        "system",
        None,
        {"active": active, "reason": payload.reason or ""},
    )
    await db.commit()
    await bus.publish("guard.kill_switch", {"active": active, "reason": payload.reason})
    return await guard_service.status(db)


@router.put("/budget")
async def update_budget(payload: BudgetRequest, db: AsyncSession = Depends(get_db)):
    await guard_service.set_setting(
        db,
        guard_service.BUDGET_CAP_KEY,
        f"{payload.daily_budget_cap_usd:.2f}",
        label="Günlük Harcama Limiti (USD)",
    )
    await log_action(
        db,
        "guard.budget",
        "system",
        None,
        {"daily_budget_cap_usd": payload.daily_budget_cap_usd},
    )
    await db.commit()
    await bus.publish("guard.budget", {"cap_usd": payload.daily_budget_cap_usd})
    return await guard_service.status(db)
