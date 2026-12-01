"""Radar servisi — trend tarama ve trend hijack (simülasyon + gerçek adaptör iskeleti)."""
from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..comedy_data import RADAR_SEEDS
from ..config import settings
from ..models import Pattern, RadarItem


async def scan_trends(db: AsyncSession, limit: int = 5) -> list[RadarItem]:
    """Yeni trend kayıtları üretir. Gerçek API anahtarı yoksa simülasyon kullanır."""
    existing = (await db.execute(select(RadarItem.source_url))).scalars().all()
    rng = random.Random(int(datetime.now(timezone.utc).timestamp()) // 60)
    created: list[RadarItem] = []
    pool = list(RADAR_SEEDS)
    rng.shuffle(pool)
    for seed in pool[:limit]:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
        source_url = f"https://www.{seed['platform'].replace('instagram_reels','instagram.com').replace('youtube_shorts','youtube.com').replace('tiktok','tiktok.com')}/@roachlab-radar/{stamp}-{rng.randint(100,999)}"
        if any(str(url).startswith(source_url) for url in existing):
            continue
        item = RadarItem(
            platform=seed["platform"],
            source_url=source_url,
            creator_handle=seed["creator_handle"],
            caption_text=seed["caption_text"],
            transcript_or_hook=seed["transcript_or_hook"],
            views=int(seed["views"] * rng.uniform(0.85, 1.15)),
            likes=int(seed["likes"] * rng.uniform(0.85, 1.15)),
            comments=int(seed["comments"] * rng.uniform(0.85, 1.15)),
            shares=int(seed["shares"] * rng.uniform(0.85, 1.15)),
            velocity_score=round(float(seed["velocity_score"]) * rng.uniform(0.9, 1.1), 2),
            detected_mechanic=seed["detected_mechanic"],
            is_trending_sound=bool(seed["is_trending_sound"]),
            status="new",
        )
        db.add(item)
        created.append(item)
    await db.flush()
    for item in created:
        await db.refresh(item)
    return created


async def convert_to_pattern(db: AsyncSession, item: RadarItem) -> Pattern | None:
    if item.converted_to_pattern:
        result = await db.execute(select(Pattern).where(Pattern.slug == item.detected_mechanic))
        return result.scalar_one_or_none()
    slug = item.detected_mechanic or f"radar_{item.id}"
    existing = (await db.execute(select(Pattern).where(Pattern.slug == slug))).scalar_one_or_none()
    if existing:
        existing.weight_score = min(10.0, existing.weight_score + 0.2)
        existing.usage_count += 1
        item.converted_to_pattern = True
        item.status = "converted"
        await db.flush()
        return existing
    pattern = Pattern(
        name=f"Radar: {item.caption_text[:40] or slug}",
        slug=slug,
        category="loop_pattern",
        description=(
            f"{item.platform} üzerinde {item.velocity_score}x ivme ile tespit edildi. "
            f"Kanca: {item.transcript_or_hook[:180]}"
        ),
        weight_score=min(10.0, 6.0 + item.velocity_score),
        usage_count=1,
        cooldown_hours=12,
    )
    db.add(pattern)
    item.converted_to_pattern = True
    item.status = "converted"
    await db.flush()
    return pattern


def adapt_idea(item: RadarItem) -> str:
    """Trend içeriği böcek dünyasına çevirir (deterministik, Türkçe)."""
    mechanic_hooks = {
        "ton_kirilmasi": "Sakin bir belgesel girişi... iki saniye bile sürmedi.",
        "ters_kose": "İnsan görünce kaçması gereken böcek, ona sarılmaya karar verdi.",
        "sert_cikis": "Toplantıyı terk eden kıdemli, aslında sadece kırıntı istiyordu.",
        "absurt_ikna": "Buzdolabı motoru değil, insanların böcek izleme cihazıydı.",
        "kendi_kendini_baltalama": "Kusursuz plan, ilk saniyede panikle çöküyor.",
        "sahte_jargon": "Böcek ekibi 'karanlıkta senkronizasyon' toplantısı yapıyor.",
        "pasif_agresif": "Kıdemli böcek kırıldı ama asla söylemeyecek.",
    }
    hook = mechanic_hooks.get(item.detected_mechanic, "Trend bir an, böcek dünyasına taşındı.")
    return (
        f"{hook} İlham: {item.creator_handle} — \"{item.caption_text[:100]}\". "
        f"Bizim dünyada karşılığı: {item.transcript_or_hook[:140]}"
    )
