"""Güvenlik kalkanı servisi — Acil Durdurma (kill switch) + günlük harcama limiti.

Kill switch `system_settings.kill_switch_active` bayrağında tutulur. Bayrak
aktifken otomatik TikTok paylaşımı, APScheduler işleri ve yeni LLM/TTS/Video
üretimleri durur. Harcama limiti `system_settings.daily_budget_cap_usd` ile
yönetilir ve günün tahmini üretim maliyeti (videolar + senaryolar) toplanır.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Script, SystemSetting, Video

KILL_SWITCH_KEY = "kill_switch_active"
BUDGET_CAP_KEY = "daily_budget_cap_usd"
DEFAULT_BUDGET_CAP_USD = 5.0
# LLM + eleştirmen döngüsü için kaba tahmin (senaryo başına).
SCRIPT_COST_USD = 0.0025

_CACHE_TTL_SECONDS = 2.0
_cache: dict[str, Any] = {"active": False, "at": 0.0}


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on", "active"}


def _as_float(value: str | None, default: float) -> float:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def _today_start() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


# ------------------------------------------------------------------ ayar erişimi
async def get_setting(db: AsyncSession, key: str) -> str | None:
    item = (await db.execute(select(SystemSetting).where(SystemSetting.key == key))).scalar_one_or_none()
    return item.value if item else None


async def set_setting(
    db: AsyncSession,
    key: str,
    value: str,
    *,
    label: str | None = None,
    is_secret: bool = False,
) -> SystemSetting:
    item = (await db.execute(select(SystemSetting).where(SystemSetting.key == key))).scalar_one_or_none()
    if item is None:
        item = SystemSetting(key=key, label=label or key, is_secret=is_secret)
        db.add(item)
    item.value = value
    await db.flush()
    return item


# ------------------------------------------------------------------ kill switch
async def kill_switch_active(db: AsyncSession) -> bool:
    """Bayrağı veritabanından okur ve süreç içi önbelleği tazeler."""
    active = _truthy(await get_setting(db, KILL_SWITCH_KEY))
    _cache["active"] = active
    _cache["at"] = time.monotonic()
    return active


def kill_switch_cached() -> bool:
    """Alt katmanlar (TikTok, render) için son bilinen durum."""
    return bool(_cache["active"])


async def ensure_defaults(db: AsyncSession) -> list[str]:
    """İlk açılışta güvenlik ayarlarını varsayılan değerlerle oluşturur."""
    created: list[str] = []
    defaults = [
        (KILL_SWITCH_KEY, "false", "Acil Durdurma (Kill Switch)"),
        (BUDGET_CAP_KEY, f"{DEFAULT_BUDGET_CAP_USD:.2f}", "Günlük Harcama Limiti (USD)"),
    ]
    for key, value, label in defaults:
        if await get_setting(db, key) is None:
            await set_setting(db, key, value, label=label)
            created.append(key)
    if created:
        await db.commit()
    return created


async def set_kill_switch(db: AsyncSession, active: bool) -> bool:
    await set_setting(
        db,
        KILL_SWITCH_KEY,
        "true" if active else "false",
        label="Acil Durdurma (Kill Switch)",
    )
    _cache["active"] = bool(active)
    _cache["at"] = time.monotonic()
    return bool(active)


# ------------------------------------------------------------------ bütçe
async def budget_snapshot(db: AsyncSession) -> dict[str, Any]:
    """Bugünün tahmini üretim maliyeti ve limit durumu."""
    start = _today_start()
    video_cost = (
        await db.execute(
            select(func.coalesce(func.sum(Video.estimated_cost_usd), 0.0)).where(Video.created_at >= start)
        )
    ).scalar_one()
    scripts_today = (
        await db.execute(select(func.count(Script.id)).where(Script.created_at >= start))
    ).scalar_one()
    spent = round(float(video_cost or 0.0) + float(scripts_today or 0) * SCRIPT_COST_USD, 4)
    cap = _as_float(await get_setting(db, BUDGET_CAP_KEY), DEFAULT_BUDGET_CAP_USD)
    unlimited = cap <= 0
    remaining = None if unlimited else round(max(0.0, cap - spent), 4)
    return {
        "cap_usd": None if unlimited else round(cap, 2),
        "spent_usd": spent,
        "remaining_usd": remaining,
        "unlimited": unlimited,
        "exceeded": False if unlimited else spent >= cap,
        "percent": 0.0 if unlimited else round(min(100.0, (spent / cap) * 100), 1) if cap else 100.0,
        "videos_today": int(
            (await db.execute(select(func.count(Video.id)).where(Video.created_at >= start))).scalar_one()
        ),
        "scripts_today": int(scripts_today or 0),
        "date": start.date().isoformat(),
    }


async def status(db: AsyncSession) -> dict[str, Any]:
    """Arayüz üst barı için tek çağrıda kalkan durumu."""
    active = await kill_switch_active(db)
    budget = await budget_snapshot(db)
    return {
        "kill_switch_active": active,
        "budget": budget,
        "generation_blocked": active or budget["exceeded"],
        "block_reason": (
            "Acil durdurma aktif" if active else ("Günlük harcama limiti aşıldı" if budget["exceeded"] else None)
        ),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


async def assert_generation_allowed(
    db: AsyncSession,
    *,
    action: str = "generation",
    estimated_cost_usd: float = 0.0,
) -> dict[str, Any]:
    """Kill switch veya bütçe limiti engelliyorsa 423 fırlatır."""
    if await kill_switch_active(db):
        raise HTTPException(
            423,
            detail="Acil durdurma aktif. Yeni üretim, render ve otomatik paylaşım kapalı. "
            "Komuta Merkezi'ndeki kırmızı butondan kapatabilirsiniz.",
        )
    snapshot = await budget_snapshot(db)
    if not snapshot["unlimited"] and snapshot["cap_usd"]:
        projected = snapshot["spent_usd"] + max(0.0, float(estimated_cost_usd))
        if projected > float(snapshot["cap_usd"]):
            raise HTTPException(
                423,
                detail=(
                    f"Günlük harcama limiti aşıldı (${snapshot['spent_usd']:.2f} / "
                    f"${snapshot['cap_usd']:.2f}). Yeni {action} engellendi — Ayarlar > Güvenlik'ten "
                    "limiti yükseltebilirsiniz."
                ),
            )
    return snapshot
