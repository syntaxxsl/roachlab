"""RoachLab v3 — yeni modül uçları (simülasyon + temiz adaptör iskeleti)."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models import (
    Blooper,
    MerchItem,
    NewsItem,
    Script,
    Video,
)
from ..services import guard_service, studio_service
from .common import row, rows

router = APIRouter(prefix="/api/v3", tags=["v3"])


# ---- Paket A1: Voice-to-Script (simülasyon) ----
@router.post("/voice-to-script")
async def voice_to_script(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="voice-to-script", estimated_cost_usd=guard_service.SCRIPT_COST_USD)
    seed = (payload.get("seed_text") or payload.get("transcript") or "").strip() or "ıslak fayansa düşen terlik"
    shots = [
        {"shot_no": 1, "time": "0-3s", "visual": "Makro: terlik havada, su damlası donmuş", "dialogue": f"{seed} — ilk saniye", "sfx": "splash"},
        {"shot_no": 2, "time": "3-7s", "visual": "Böcek gözleri büyüyor, kamera pan", "dialogue": "Bu bir tuzak mı?", "sfx": "gasp"},
        {"shot_no": 3, "time": "7-11s", "visual": "Terlik yere çarpar, su sıçrar", "dialogue": "Hayır, sadece temizlik!", "sfx": "thud+water"},
        {"shot_no": 4, "time": "11-14s", "visual": "Böcek kaçar, ekran kararır", "dialogue": "Kaç!", "sfx": "scurry"},
    ]
    return {"ok": True, "seed": seed, "storyboard": shots, "sfx_timeline": [s["sfx"] for s in shots]}


# ---- Paket A6: Text-to-SFX (simülasyon) ----
@router.post("/text-to-sfx")
async def text_to_sfx(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="text-to-sfx", estimated_cost_usd=0.001)
    action = (payload.get("action") or "ıslak fayansa düşen terlik").strip()
    return {"ok": True, "action": action, "sfx_url": f"simulated://sfx/{abs(hash(action)) % 10000}.mp3", "duration_sec": 1.2, "provider": "elevenlabs-sfx (sim)"}


# ---- Paket B8: Swipe-Away Test (simülasyon) ----
@router.post("/swipe-test")
async def swipe_test(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="swipe-test", estimated_cost_usd=0.002)
    profiles = ["Sabırsız Kaydırıcı", "Kara Mizah Sever", "Standart TikTok Kullanıcısı"]
    shots = payload.get("shots") or []
    report = []
    for p in profiles:
        drop = random.choice([2, 3, 5, 7, 9])
        reason = random.choice(["hook zayıf", "tempo düştü", "görsel okunmaz", "altyazı çok hızlı"])
        report.append({"profile": p, "drop_second": drop, "reason": reason, "completion_pct": round((drop / 14) * 100, 1)})
    return {"ok": True, "report": report, "avg_drop_second": round(sum(r["drop_second"] for r in report) / len(report), 1)}


# ---- Paket C15: Cover / Hook Frame (simülasyon) ----
@router.post("/cover")
async def cover(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="cover", estimated_cost_usd=0.001)
    script_id = payload.get("script_id")
    title = "ROACHLAB"
    if script_id:
        s = await db.get(Script, script_id)
        if s:
            title = (s.hook_0_2s or s.title or title)[:24].upper()
    return {"ok": True, "cover_text": title, "frame_hint": "en vurucu kare + 2-3 kelime", "grid_preview": "3x3 TikTok grid (sim)"}


# ---- Paket C17: Auto-Swap B-Variant (simülasyon) ----
@router.post("/auto-swap")
async def auto_swap(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="auto-swap", estimated_cost_usd=0.001)
    video_id = payload.get("video_id")
    if not video_id:
        raise HTTPException(400, "video_id gerekli")
    v = await db.get(Video, video_id)
    if not v:
        raise HTTPException(404, "Video bulunamadı")
    return {"ok": True, "video_id": video_id, "action": "başlık ve kapak B varyantına alındı (sim)", "status": v.production_status}


# ---- Paket C18: Auto-Dubbing (simülasyon) ----
@router.post("/dub")
async def dub(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="auto-dub", estimated_cost_usd=0.005)
    video_id = payload.get("video_id")
    langs = payload.get("languages") or ["en", "es", "ar"]
    return {"ok": True, "video_id": video_id, "languages": langs, "status": "queued", "note": "Ses+altyazı uyarlaması (render yok)"}


# ---- Paket C16: Cross-Post (simülasyon) ----
@router.post("/cross-post")
async def cross_post(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="cross-post", estimated_cost_usd=0.001)
    video_id = payload.get("video_id")
    platforms = payload.get("platforms") or ["tiktok", "reels", "youtube_shorts"]
    schedule = [
        {"platform": "tiktok", "at": "19:00"},
        {"platform": "reels", "at": "21:00"},
        {"platform": "youtube_shorts", "at": "+1 gün 13:00"},
    ]
    return {"ok": True, "video_id": video_id, "platforms": platforms, "schedule": schedule}


# ---- Paket B12: Multimodal Autopsy (simülasyon) ----
@router.post("/autopsy")
async def autopsy(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="autopsy", estimated_cost_usd=0.002)
    return {
        "ok": True,
        "warnings": [
            {"frame": 12, "issue": "karanlık sahne (parlaklık < 0.3)"},
            {"frame": 45, "issue": "altyazı kadraj dışında"},
        ],
        "score": 7.2,
    }


# ---- Paket C13/C14: Comment Bot & Fan Cameo (simülasyon) ----
@router.post("/comment-reply")
async def comment_reply(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="comment-reply", estimated_cost_usd=0.001)
    persona = payload.get("persona", "biyikli")
    text = "Bu kırıntıyı ben de fark ettim, afiyet olsun." if persona == "biyikli" else "Abi bu ne ya, ben de denicem!"
    return {"ok": True, "persona": persona, "reply": text}


@router.post("/fan-cameo")
async def fan_cameo(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="fan-cameo", estimated_cost_usd=guard_service.SCRIPT_COST_USD)
    fan = payload.get("fan_name", "Takipçi")
    return {"ok": True, "fan": fan, "role": "Konuk Böcek", "script_seed": f"{fan} mini dünyaya konuk oldu."}


# ---- Paket D19: Blooper vault ----
@router.post("/bloopers")
async def create_blooper(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="blooper", estimated_cost_usd=0.001)
    item = Blooper(
        video_id=payload.get("video_id"),
        title=payload.get("title", "Çekim hatası"),
        file_url=payload.get("file_url", ""),
        reason=payload.get("reason", ""),
    )
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.get("/bloopers")
async def list_bloopers(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    items = list((await db.execute(select(Blooper).order_by(Blooper.created_at.desc()))).scalars().all())
    return rows(items)


# ---- Paket D20: Merch trigger ----
@router.post("/merch")
async def create_merch(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="merch", estimated_cost_usd=0.001)
    item = MerchItem(
        script_id=payload.get("script_id"),
        video_id=payload.get("video_id"),
        title=payload.get("title", "Viral replik"),
        kind=payload.get("kind", "sticker"),
        image_url=payload.get("image_url", ""),
    )
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


# ---- Paket D22: Weekly digest (simülasyon) ----
@router.post("/weekly-digest")
async def weekly_digest(db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="weekly-digest", estimated_cost_usd=0.001)
    return {
        "ok": True,
        "summary": "Haftalık izlenme: 1.2M, en iyi kanca: 'Bu bir tuzak mı?', API maliyeti: $4.20, tahmini gelir: $120",
        "strategy": "Önümüzdeki hafta: ihanet bölümü + 2 B-roll yeniden kullanım.",
    }


# ---- Paket D21: Lo-Fi stream config (simülasyon) ----
@router.post("/lofi-stream")
async def lofi_stream(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="lofi-stream", estimated_cost_usd=0.001)
    return {
        "ok": True,
        "ffmpeg_command": "ffmpeg -re -i loop.mp4 -i ambient.mp3 -c:v libx264 -preset veryfast -b:v 2500k -maxrate 2500k -bufsize 5000k -g 60 -c:a aac -b:a 128k -f flv rtmp://a.rtmp.youtube.com/live2/KEY",
        "note": "7/24 mini-dünya canlı yayın yapılandırması (sim)",
    }


# ---- Paket B10: News-to-Roach ----
@router.post("/news")
async def add_news(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="news", estimated_cost_usd=0.001)
    item = NewsItem(headline=payload.get("headline", ""), source=payload.get("source", ""), url=payload.get("url", ""))
    item.adapted_idea = f"Böcek dünyasında: {item.headline[:80]} — mini-dünya komedisine uyarlandı."
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.get("/news")
async def list_news(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    items = list((await db.execute(select(NewsItem).order_by(NewsItem.created_at.desc()))).scalars().all())
    return rows(items)


@router.post("/news/{news_id}/hijack")
async def hijack_news(news_id: int, payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="news hijack", estimated_cost_usd=guard_service.SCRIPT_COST_USD)
    item = await db.get(NewsItem, news_id)
    if not item:
        raise HTTPException(404, "Haber bulunamadı")
    from ..services import studio_service
    script = await studio_service.generate_script(db, channel_id=payload.get("channel_id"), seed_input=item.adapted_idea, target_duration_sec=14, auto_critic=True)
    item.script_id = script.id
    await db.commit()
    return {"ok": True, "script_id": script.id, "title": script.title}


# ---- Paket B11: Seasonal planner ----
@router.post("/seasonal")
async def add_seasonal(payload: dict, db: AsyncSession = Depends(get_db)):
    from ..models import SeasonalEvent
    await guard_service.assert_generation_allowed(db, action="seasonal", estimated_cost_usd=0.001)
    item = SeasonalEvent(name=payload.get("name", ""), event_date=payload.get("event_date", ""), concept=payload.get("concept", ""))
    db.add(item)
    await db.flush()
    await db.commit()
    await db.refresh(item)
    return row(item)


@router.get("/seasonal")
async def list_seasonal(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from ..models import SeasonalEvent
    items = list((await db.execute(select(SeasonalEvent).order_by(SeasonalEvent.created_at.desc()))).scalars().all())
    return rows(items)


# ---- Paket A2: FFmpeg Audio Mastering / Ducking ----
@router.post("/audio-master")
async def audio_master(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="audio-master", estimated_cost_usd=0.001)
    voice = payload.get("voice_track", "voice.wav")
    music = payload.get("music_track", "music.wav")
    duck_db = payload.get("duck_db", -12)
    target_lufs = payload.get("target_lufs", -14)
    cmd = (
        f"ffmpeg -i {voice} -i {music} -filter_complex "
        f"\"[1:a]volume={duck_db}dB,sidechaincompress=threshold=0.02:ratio=8:attack=5:release=200[music];"
        f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2,volume={target_lufs}LUFS[out]\" "
        f"-map \"[out]\" -c:a aac -b:a 192k mastered.mp4"
    )
    return {
        "ok": True,
        "ffmpeg_command": cmd,
        "voice_track": voice,
        "music_track": music,
        "duck_db": duck_db,
        "target_lufs": target_lufs,
        "note": "Ses ducking + LUFS normalizasyon (sim)",
    }


# ---- Paket A3: Metadata Scrubber ----
@router.post("/metadata-scrub")
async def metadata_scrub(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="metadata-scrub", estimated_cost_usd=0.0005)
    title = payload.get("title", "")
    tags = payload.get("tags", [])
    scrubbed_title = title.replace("AI", "").replace("ai", "").strip() or title
    scrubbed_tags = [t for t in tags if "ai" not in str(t).lower()]
    return {
        "ok": True,
        "original_title": title,
        "scrubbed_title": scrubbed_title,
        "original_tags": tags,
        "scrubbed_tags": scrubbed_tags,
        "removed_fields": ["xmp:CreatorTool", "exif:Software", "tiktok:ai_generated"],
        "note": "AI izleri ve meta veri temizlendi (sim)",
    }


# ---- Paket A4: Smart Cost Router ----
@router.post("/cost-route")
async def cost_route(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="cost-route", estimated_cost_usd=0.0001)
    task = payload.get("task", "script")
    groq_active = bool(settings.openai_api_key) and "groq" in settings.openai_base_url
    if groq_active:
        script_rec = {
            "provider": "groq",
            "model_premium": "llama-3.3-70b-versatile",
            "model_economic": "llama-3.1-8b-instant",
            "cost_per_call": 0.0,
            "quality": 9.0,
        }
    else:
        script_rec = {"provider": "gpt-4o-mini", "cost_per_call": 0.0003, "quality": 8.2}
    providers = {
        "script": script_rec,
        "tts": {"provider": "edge-tts (free)" if not settings.elevenlabs_api_key else "elevenlabs", "cost_per_call": 0.0 if not settings.elevenlabs_api_key else 0.012, "quality": 8.5},
        "video": {"provider": "runway", "cost_per_call": 0.06, "quality": 8.5},
        "sfx": {"provider": "elevenlabs-sfx", "cost_per_call": 0.001, "quality": 8.0},
        "image": {"provider": "flux", "cost_per_call": 0.004, "quality": 8.7},
    }
    rec = providers.get(task, providers["script"])
    return {"ok": True, "task": task, "recommendation": rec, "alternatives": list(providers.values())[:3], "groq_active": groq_active}


# ---- Paket A5: Kinetic Subtitles (Kelime Bazlı) ----
@router.post("/kinetic-subtitles")
async def kinetic_subtitles(payload: dict, db: AsyncSession = Depends(get_db)):
    await guard_service.assert_generation_allowed(db, action="kinetic-subtitles", estimated_cost_usd=0.001)
    text = payload.get("text", "")
    words = text.split()
    timing = []
    cursor = 0.0
    for i, w in enumerate(words):
        dur = max(0.18, min(0.45, len(w) * 0.06))
        timing.append({"word": w, "start": round(cursor, 2), "end": round(cursor + dur, 2), "emphasis": i % 5 == 0})
        cursor += dur + 0.04
    return {"ok": True, "word_count": len(words), "total_sec": round(cursor, 2), "timing": timing}


# ---- Paket B4: Smart Cost Router alias for UI ----
# (already covered by /cost-route)
