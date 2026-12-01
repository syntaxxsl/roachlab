"""Seed servisi — tüm tablolara gerçekçi Türkçe böcek/mini-dünya komedi verisi.

Harici API anahtarı olmadan da 8 sayfanın tamamı dolu görünür.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..comedy_data import (
    CHARACTERS,
    COMMENTS,
    ENVIRONMENTS,
    IDEAS,
    PATTERNS,
    RADAR_SEEDS,
    SERIES,
)
from ..models import (
    AuditLog,
    Channel,
    CharacterBible,
    CommentInsight,
    EnvironmentBible,
    LoreEvent,
    Pattern,
    RadarItem,
    Script,
    Series,
    SystemSetting,
    TikTokMetric,
    Video,
    ScheduleQueueItem,
)
from . import critic_service
from .llm_service import simulate_payload
from ..config import settings


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _seed_settings(db: AsyncSession) -> None:
    settings_rows = [
        ("openai_api_key", "", True, "OpenAI / LLM API Anahtarı"),
        ("elevenlabs_api_key", "", True, "ElevenLabs TTS Anahtarı"),
        ("video_api_key", "", True, "Video Render API Anahtarı"),
        ("tiktok_access_token", "", True, "TikTok Access Token"),
        ("tiktok_open_id", "", False, "TikTok Open ID"),
        ("telegram_bot_token", "", True, "Telegram Bot Token"),
        ("telegram_chat_id", "", False, "Telegram Chat ID"),
        ("llm_model", settings.llm_model, False, "LLM Modeli"),
        ("video_provider", "simulated", False, "Video Sağlayıcı"),
        ("simulation_mode", "true" if settings.simulation_mode else "false", False, "Simülasyon Modu"),
        ("auto_publish_default", "approval_required", False, "Varsayılan Yayın Modu"),
        ("daily_limit_default", "6", False, "Varsayılan Günlük Limit"),
        ("guard_strictness", "balanced", False, "Compliance Guard Seviyesi"),
        ("app_language", "tr", False, "Arayüz Dili"),
        ("seed_version", "2.0", False, "Seed Sürümü"),
    ]
    for key, value, secret, label in settings_rows:
        db.add(SystemSetting(key=key, value=value, is_secret=secret, label=label))


async def _seed_channels(db: AsyncSession) -> list[Channel]:
    channels = [
        Channel(
            name="RoachLab TR",
            language="tr",
            platform="tiktok",
            handle="@roachlab.tr",
            status="active",
            daily_limit=6,
            shadowban_risk_score=14.0,
            brand_color="#A3E635",
        ),
        Channel(
            name="RoachLab Global EN",
            language="en",
            platform="tiktok",
            handle="@roachlab.global",
            status="active",
            daily_limit=4,
            shadowban_risk_score=9.0,
            brand_color="#38BDF8",
        ),
        Channel(
            name="RoachLab Reels",
            language="tr",
            platform="instagram_reels",
            handle="@roachlab.reels",
            status="warming",
            daily_limit=3,
            shadowban_risk_score=32.0,
            brand_color="#F472B6",
        ),
        Channel(
            name="RoachLab Shorts",
            language="tr",
            platform="youtube_shorts",
            handle="@roachlab.shorts",
            status="active",
            daily_limit=5,
            shadowban_risk_score=11.0,
            brand_color="#F59E0B",
        ),
    ]
    db.add_all(channels)
    await db.flush()
    for channel in channels:
        await db.refresh(channel)
    return channels


async def _seed_patterns(db: AsyncSession) -> list[Pattern]:
    patterns: list[Pattern] = []
    for index, item in enumerate(PATTERNS):
        pattern = Pattern(
            name=item["name"],
            slug=item["slug"],
            category=item["category"],
            description=item["description"],
            weight_score=item["weight_score"],
            usage_count=random.randint(6, 42),
            avg_retention_rate=round(random.uniform(54, 88), 1),
            avg_engagement_rate=round(random.uniform(6, 19), 1),
            cooldown_hours=item["cooldown_hours"],
            last_used_at=_now() - timedelta(hours=random.randint(2, 60)),
            is_blacklisted=False,
        )
        patterns.append(pattern)
    patterns.append(
        Pattern(
            name="Klişe 'Böcek değil o, kiracı' Esprisi",
            slug="klise_kirasi",
            category="comedy_mechanic",
            description="İlk 40 videoda kullanıldı, artık izleyici tarafından ezberlendi.",
            weight_score=2.1,
            usage_count=41,
            avg_retention_rate=31.0,
            avg_engagement_rate=2.2,
            cooldown_hours=72,
            is_blacklisted=True,
            blacklist_reason="Aşırı kullanım: yorumlarda 'yine mi' tepkisi aldı.",
        )
    )
    db.add_all(patterns)
    await db.flush()
    for pattern in patterns:
        await db.refresh(pattern)
    return patterns


async def _seed_characters(db: AsyncSession) -> list[CharacterBible]:
    palettes = ["#A3E635", "#38BDF8", "#F59E0B", "#F472B6", "#C084FC"]
    characters: list[CharacterBible] = []
    for index, item in enumerate(CHARACTERS):
        references = [
            {
                "expression": expression,
                "image_url": f"/api/art/portrait?name={item['name'].replace(' ', '+')}&expr={expression}&color={palettes[index].lstrip('#')}",
                "prompt": f"{item['visual_prompt_lock']}, expression: {expression}",
            }
            for expression in item["expressions"]
        ]
        character = CharacterBible(
            name=item["name"],
            archetype_role=item["archetype_role"],
            visual_prompt_lock=item["visual_prompt_lock"],
            reference_images_json=references,
            voice_profile_id=f"roachlab-voice-{index + 1}",
            tone_style=item["tone_style"],
            catchphrase_style=item["catchphrase_style"],
            speaking_pace=round(0.78 + index * 0.09, 2),
            is_active=True,
            usage_count=random.randint(3, 18),
        )
        characters.append(character)
    db.add_all(characters)
    await db.flush()
    for character in characters:
        await db.refresh(character)
    return characters


async def _seed_environments(db: AsyncSession) -> list[EnvironmentBible]:
    environments = [
        EnvironmentBible(
            name=item["name"],
            visual_prompt_lock=item["visual_prompt_lock"],
            lighting_style=item["lighting_style"],
            ambient_sfx=item["ambient_sfx"],
            is_active=True,
            usage_count=random.randint(4, 22),
        )
        for item in ENVIRONMENTS
    ]
    db.add_all(environments)
    await db.flush()
    for env in environments:
        await db.refresh(env)
    return environments


async def _seed_series(db: AsyncSession, channels: list[Channel], characters: list[CharacterBible]) -> list[Series]:
    series: list[Series] = []
    for index, item in enumerate(SERIES):
        cast = [
            characters[0].id,
            characters[1].id,
            characters[index % len(characters)].id,
        ]
        s = Series(
            channel_id=channels[0].id if index < 2 else channels[1].id,
            title=item["title"],
            premise=item["premise"],
            target_episodes=item["target_episodes"],
            current_episode=item["current_episode"],
            status="active",
            characters_json=[{"id": cid} for cid in dict.fromkeys(cast)],
        )
        series.append(s)
    db.add_all(series)
    await db.flush()
    for s in series:
        await db.refresh(s)
    return series


async def _seed_lore(db: AsyncSession, series: list[Series], characters: list[CharacterBible]) -> None:
    summaries = [
        (series[0], "Bölüm 3", "Terlikten kaçan Bıyıklı, o günden beri gölge görünce irkiliyor.", [characters[0].id, characters[1].id]),
        (series[0], "Bölüm 5", "Çömez, buzdolabı altında eski bir cips paketi buldu; aile yadigârı ilan edildi.", [characters[1].id]),
        (series[0], "Bölüm 6", "Bıyıklı, 'sakin olun' derken kendisi ilk kaçan oldu. Ekip hâlâ konuşuyor.", [characters[0].id]),
        (series[1], "Bölüm 2", "Gözlüklü, giderdeki yankıyı kaydedip 'evrenin mesajı' olarak yorumladı.", [characters[2].id]),
        (series[1], "Bölüm 3", "Komplocu, prizdeki standby ışığının kendisini takip ettiğini iddia etti.", [characters[2].id, characters[1].id]),
        (series[2], "Bölüm 1", "Buzdolabı altında kaybolan bir çay kaşığı 'medeniyet kurucusu' ilan edildi.", [characters[0].id, characters[2].id]),
        (series[2], "Bölüm 2", "Ekip, kırıntı haritası çizerken haritanın kendisini yedi.", [characters[1].id]),
    ]
    for s, ref, summary, ids in summaries:
        db.add(
            LoreEvent(
                series_id=s.id,
                episode_ref=ref,
                event_summary=summary,
                involved_characters_json=ids,
                callback_count=random.randint(0, 4),
                created_at=_now() - timedelta(days=random.randint(1, 20)),
            )
        )


async def _seed_radar(db: AsyncSession) -> list[RadarItem]:
    """Sosyal medya radarını doldurur; bazı kayıtlar adapte/çevrilmiş olarak gelir."""
    rng = random.Random(42)
    statuses = ["new", "new", "adapted", "new", "converted", "new", "adapted", "new", "converted"]
    items: list[RadarItem] = []
    for idx, seed in enumerate(RADAR_SEEDS[: len(statuses)]):
        status = statuses[idx]
        platform = seed["platform"]
        host = {
            "tiktok": "tiktok.com",
            "instagram_reels": "instagram.com",
            "youtube_shorts": "youtube.com",
        }.get(platform, "tiktok.com")
        item = RadarItem(
            platform=platform,
            source_url=f"https://www.{host}/{seed['creator_handle'].lstrip('@')}/video/{90_000_000 + idx}",
            creator_handle=seed["creator_handle"],
            caption_text=seed["caption_text"],
            transcript_or_hook=seed["transcript_or_hook"],
            views=int(seed["views"]),
            likes=int(seed["likes"]),
            comments=int(seed["comments"]),
            shares=int(seed["shares"]),
            velocity_score=round(float(seed["velocity_score"]) * rng.uniform(0.95, 1.08), 2),
            detected_mechanic=seed["detected_mechanic"],
            is_trending_sound=bool(seed["is_trending_sound"]),
            converted_to_pattern=status == "converted",
            status=status,
            created_at=_now() - timedelta(hours=rng.randint(1, 70)),
        )
        db.add(item)
        items.append(item)
    await db.flush()
    return items


async def _seed_scripts(
    db: AsyncSession,
    channels: list[Channel],
    patterns: list[Pattern],
    environments: list[EnvironmentBible],
    characters: list[CharacterBible],
    series: list[Series],
) -> list[Script]:
    rng = random.Random(42)
    scripts: list[Script] = []
    statuses = ["ready", "ready", "ready", "critic_approved", "critic_approved", "draft", "draft", "idea", "ready", "ready", "archived", "ready", "critic_approved", "ready"]
    for i in range(14):
        pattern = patterns[i % len(PATTERNS)]
        env = environments[i % len(environments)]
        lead = characters[i % 3]
        foil = characters[(i + 1) % 3]
        third = characters[2]
        s = series[i % len(series)]
        idea = IDEAS[i % len(IDEAS)]
        context = {
            "seed_input": idea,
            "series_title": s.title,
            "pattern_slug": pattern.slug,
            "environment_name": env.name,
            "lead_name": lead.name,
            "foil_name": foil.name,
            "third_name": third.name,
            "target_duration_sec": 14,
        }
        payload = simulate_payload(context)
        result = critic_service.critique(payload, pattern.weight_score)
        score = result["score"]
        if score < 8 and i % 3 != 1:
            payload = critic_service.revise(payload, result, seed=payload["title"] + str(i))
            result = critic_service.critique(payload, pattern.weight_score)
            score = result["score"]
        if i == 4:
            score = 6.4
        status = statuses[i]
        if i == 10:
            payload["shots_json"][2]["dialogue"] = "Bu salak plan yüzünden hepimiz yakalanacağız, lan!"
            payload["compliance_status"] = "censored"
        scripts.append(
            Script(
                channel_id=channels[i % len(channels)].id,
                series_id=s.id,
                pattern_id=pattern.id,
                environment_id=env.id,
                title=payload["title"],
                seed_input=idea,
                lead_character_id=lead.id,
                foil_character_id=foil.id,
                third_character_id=third.id,
                shots_json=payload["shots_json"],
                hook_0_2s=payload["hook_0_2s"],
                hook_ab_variants_json=payload["hook_ab_variants_json"],
                hook_sharpness_score=payload["hook_sharpness_score"],
                critic_score=round(score, 1),
                critic_feedback=result["feedback"],
                target_duration_sec=14,
                words_per_sec_pace=payload["words_per_sec_pace"],
                sfx_timeline_json=payload["sfx_timeline_json"],
                subtitle_style_json=payload["subtitle_style_json"],
                caption_variants_json=payload["caption_variants_json"],
                video_prompt_9x16=payload["video_prompt_9x16"],
                compliance_status="censored" if i == 10 else "clean",
                compliance_notes="2 riskli ifade sansürlendi, [sfx: bip] eklendi." if i == 10 else "Riskli ifade yok.",
                is_sponsored=(i == 3),
                interactive_poll_question=payload["interactive_poll_question"],
                status=status,
                created_at=_now() - timedelta(days=rng.randint(0, 9), hours=rng.randint(0, 20)),
            )
        )
    db.add_all(scripts)
    await db.flush()
    for script in scripts:
        await db.refresh(script)
    return scripts


async def _seed_videos(db: AsyncSession, scripts: list[Script], channels: list[Channel]) -> list[Video]:
    videos: list[Video] = []
    ready_scripts = [s for s in scripts if s.status in {"ready", "critic_approved"}]
    for index, script in enumerate(ready_scripts[:8]):
        published = index < 4
        videos.append(
            Video(
                script_id=script.id,
                channel_id=script.channel_id,
                title=script.title,
                file_or_preview_url=f"/api/videos/{index + 1}/preview",
                thumbnail_url=f"/api/videos/{index + 1}/preview",
                duration_sec=float(script.target_duration_sec),
                production_status="published" if published else "ready",
                render_progress_pct=100,
                provider_used="simulated",
                estimated_cost_usd=round(0.018 + script.target_duration_sec * 0.0042, 4),
                tiktok_publish_id=f"sim_seed_{index + 1}" if published else None,
                tiktok_video_url=f"https://www.tiktok.com/@roachlab.tr/video/sim_seed_{index + 1}" if published else None,
                published_at=_now() - timedelta(days=index, hours=random.randint(1, 10)) if published else None,
                created_at=_now() - timedelta(days=index + 1, hours=2),
            )
        )
    # Render'da olan bir video
    if len(scripts) > 8:
        videos.append(
            Video(
                script_id=scripts[8].id,
                channel_id=scripts[8].channel_id,
                title=scripts[8].title,
                duration_sec=14,
                production_status="rendering",
                render_progress_pct=42,
                provider_used="simulated",
                estimated_cost_usd=0.076,
            )
        )
    # Yedek havuz
    for title in ["Terlik Alarmı: Kısa Sürüm", "Giderde Bir Ses Var"]:
        videos.append(
            Video(
                channel_id=channels[0].id,
                title=title,
                duration_sec=12.0,
                is_backup_pool=True,
                production_status="ready",
                render_progress_pct=100,
                provider_used="simulated",
                estimated_cost_usd=0.062,
            )
        )
    # 60+ sn derleme
    compilation = Video(
        channel_id=channels[0].id,
        title="Creator Rewards Derlemesi · 6 bölüm · 84s",
        duration_sec=84.0,
        is_compilation_60s=True,
        production_status="ready",
        render_progress_pct=100,
        provider_used="ffmpeg-compiler",
        estimated_cost_usd=0.14,
        created_at=_now() - timedelta(days=2),
    )
    videos.append(compilation)
    # Başarısız render örneği
    if len(scripts) > 9:
        videos.append(
            Video(
                script_id=scripts[9].id,
                channel_id=scripts[9].channel_id,
                title=scripts[9].title,
                duration_sec=14,
                production_status="failed",
                render_progress_pct=63,
                provider_used="simulated",
                estimated_cost_usd=0.05,
            )
        )
    db.add_all(videos)
    await db.flush()
    for video in videos:
        await db.refresh(video)
        if video.production_status == "ready" or video.production_status == "published":
            video.file_or_preview_url = f"/api/videos/{video.id}/preview"
            video.thumbnail_url = video.file_or_preview_url
    await db.flush()
    return videos


async def _seed_metrics(db: AsyncSession, videos: list[Video]) -> None:
    published = [v for v in videos if v.production_status == "published"]
    for index, video in enumerate(published):
        base = [184_000, 92_500, 341_000, 47_800][index % 4]
        windows = [("1h", 0.12, 0.75), ("6h", 0.42, 1.4), ("24h", 0.78, 2.2), ("72h", 1.0, 2.6)]
        for window, ratio, momentum in windows:
            views = int(base * ratio * random.uniform(0.9, 1.1))
            likes = int(views * random.uniform(0.08, 0.14))
            db.add(
                TikTokMetric(
                    video_id=video.id,
                    snapshot_window=window,
                    views=views,
                    likes=likes,
                    comments=int(views * random.uniform(0.004, 0.012)),
                    shares=int(views * random.uniform(0.002, 0.008)),
                    saves=int(likes * random.uniform(0.1, 0.25)),
                    completion_rate=round(random.uniform(58, 91), 1),
                    loop_rate=round(random.uniform(42, 82), 1),
                    retention_drop_second=round(random.uniform(3.0, 9.5), 1),
                    momentum_score=round(momentum * random.uniform(0.9, 1.15), 2),
                    is_winner_candidate=index < 2 and window in {"6h", "24h", "72h"},
                    estimated_revenue_usd=round(views / 1000 * random.uniform(0.02, 0.05), 4),
                    recorded_at=_now() - timedelta(hours=72 if window == "72h" else 24 if window == "24h" else 6 if window == "6h" else 1, minutes=random.randint(0, 40)),
                )
            )


async def _seed_queue(db: AsyncSession, videos: list[Video], channels: list[Channel]) -> None:
    now = _now()
    published = [v for v in videos if v.production_status == "published"]
    for index, video in enumerate(published):
        db.add(
            ScheduleQueueItem(
                video_id=video.id,
                channel_id=video.channel_id,
                platform="tiktok",
                scheduled_for=video.published_at or now - timedelta(days=index + 1),
                slot_label=(video.published_at or now).strftime("%d %b · %H:%M"),
                publish_mode="auto",
                status="published",
                retry_count=0,
                max_retries=3,
            )
        )
    ready = [v for v in videos if v.production_status == "ready" and not v.is_compilation_60s][:4]
    for index, video in enumerate(ready):
        mode = "auto" if index < 2 else "approval_required"
        scheduled = now + timedelta(minutes=25 + index * 35) if index < 2 else now + timedelta(hours=20 + index * 6)
        db.add(
            ScheduleQueueItem(
                video_id=video.id,
                channel_id=video.channel_id,
                platform="tiktok",
                scheduled_for=scheduled,
                slot_label="Prime Time" if index < 2 else "Akşam Kuşağı",
                publish_mode=mode,
                status="queued" if mode == "auto" else "awaiting_approval",
                priority_order=index,
                max_retries=3,
            )
        )
    # Dead-letter örneği
    failed_video = next((v for v in videos if v.production_status == "failed"), None)
    if failed_video:
        db.add(
            ScheduleQueueItem(
                video_id=failed_video.id,
                channel_id=failed_video.channel_id,
                platform="tiktok",
                scheduled_for=now - timedelta(hours=3),
                slot_label="Akşam Kuşağı",
                publish_mode="auto",
                status="dead_letter",
                retry_count=3,
                max_retries=3,
                last_error="Render provider timeout (3/3): 504 Gateway Timeout — video kaynağı oluşmadı.",
            )
        )
    if len(ready) > 2:
        db.add(
            ScheduleQueueItem(
                video_id=ready[2].id,
                channel_id=channels[2].id,
                platform="instagram_reels",
                scheduled_for=now + timedelta(days=2),
                slot_label="Reels · Isınma",
                publish_mode="approval_required",
                status="awaiting_approval",
                max_retries=3,
            )
        )


async def _seed_comments(db: AsyncSession, videos: list[Video], scripts: list[Script]) -> None:
    published = [v for v in videos if v.production_status == "published"]
    if not published:
        return
    for index, (author, text, likes, tag) in enumerate(COMMENTS):
        video = published[index % len(published)]
        db.add(
            CommentInsight(
                video_id=video.id,
                author_handle=author,
                comment_text=text,
                likes_count=likes,
                tag=tag,
                generated_reply_script_id=scripts[index % len(scripts)].id if tag == "series_request" else None,
                created_at=_now() - timedelta(hours=random.randint(1, 60)),
            )
        )


async def _seed_audit(db: AsyncSession) -> None:
    entries = [
        ("system", "seed.load", "system", None, "Tüm tablolar Türkçe demo verisiyle dolduruldu."),
        ("operator", "script.generate", "script", "1", "Eleştirmen 8.6 verdi, durum critic_approved."),
        ("operator", "schedule.publish", "schedule", "3", "TikTok simülasyon yüklemesi başarılı."),
        ("scheduler", "publish.retry", "schedule", "6", "Render timeout; 5 dk sonra yeniden denenecek."),
        ("scheduler", "publish.dead_letter", "schedule", "7", "3 deneme başarısız, dead-letter'a alındı."),
        ("operator", "pattern.blacklist", "pattern", "9", "Klişe espri kara listeye alındı."),
        ("operator", "metrics.sync", "channel", "1", "Son 5 videoda %48 düşüş; shadowban riski düşürüldü."),
        ("operator", "settings.update", "settings", None, "Simülasyon modu açık, API anahtarları maskeli."),
    ]
    for actor, action, entity, entity_id, detail in entries:
        db.add(
            AuditLog(
                actor=actor,
                action=action,
                entity_type=entity,
                entity_id=entity_id,
                detail=detail,
                created_at=_now() - timedelta(minutes=random.randint(4, 900)),
            )
        )


async def _apply_production_settings(db: AsyncSession) -> None:
    """Sistem ayarlarını production (sıfır başlangıç) moduna getirir."""
    rows = (await db.execute(select(SystemSetting))).scalars().all()
    for row in rows:
        if row.key == "simulation_mode":
            row.value = "false"
        elif row.key == "llm_model" and not row.value:
            row.value = settings.llm_model
    # simulation_mode yoksa ekle
    if not any(r.key == "simulation_mode" for r in rows):
        db.add(SystemSetting(key="simulation_mode", value="false", is_secret=False, label="Simülasyon Modu"))


async def seed_minimal(db: AsyncSession) -> dict[str, int]:
    """Sadece temel karakter tanımları + sistem ayarları + kanallar (sıfır başlangıç)."""
    await _seed_settings(db)
    channels = await _seed_channels(db)
    characters = await _seed_characters(db)
    await _apply_production_settings(db)
    await db.commit()
    return {
        "channels": len(channels),
        "characters": len(characters),
        "mode": "minimal",
    }


async def purge_simulation_data(db: AsyncSession) -> dict[str, int]:
    """Sahte senaryo/metric/yorum/görev/audit/series verilerini siler; sayaçları sıfırlar."""
    for model in (Script, Video, TikTokMetric, CommentInsight, ScheduleQueueItem, LoreEvent, RadarItem, AuditLog, Series):
        await db.execute(delete(model))
    # Pattern / Character / Environment kullanım sayaçlarını sıfırla
    for p in (await db.execute(select(Pattern))).scalars().all():
        p.usage_count = 0
        p.avg_retention_rate = 0.0
        p.avg_engagement_rate = 0.0
    for c in (await db.execute(select(CharacterBible))).scalars().all():
        c.usage_count = 0
    for e in (await db.execute(select(EnvironmentBible))).scalars().all():
        e.usage_count = 0
    await _apply_production_settings(db)
    await db.commit()
    return {"purged": 1}


async def seed_all(db: AsyncSession, force: bool = False) -> dict[str, int]:
    existing = (await db.execute(select(Channel.id))).scalars().first()
    if existing and not force:
        return {"skipped": 1}
    if existing and force:
        await reset_all(db, seed_after=False)

    # app_settings simulation_mode kontrolü
    sim_row = (await db.execute(select(SystemSetting).where(SystemSetting.key == "simulation_mode"))).scalar_one_or_none()
    sim_mode = True
    if sim_row is not None:
        sim_mode = str(sim_row.value).strip().lower() in {"1", "true", "yes", "on"}
    elif not settings.simulation_mode:
        sim_mode = False

    if not sim_mode or not settings.simulation_mode:
        # Minimal seed (production clean state)
        await _seed_settings(db)
        channels = await _seed_channels(db)
        characters = await _seed_characters(db)
        await _apply_production_settings(db)
        await db.commit()
        return {"channels": len(channels), "characters": len(characters), "mode": "minimal"}

    await _seed_settings(db)
    channels = await _seed_channels(db)
    patterns = await _seed_patterns(db)
    characters = await _seed_characters(db)
    environments = await _seed_environments(db)
    series = await _seed_series(db, channels, characters)
    await _seed_lore(db, series, characters)
    radar = await _seed_radar(db)
    scripts = await _seed_scripts(db, channels, patterns, environments, characters, series)
    videos = await _seed_videos(db, scripts, channels)
    await _seed_metrics(db, videos)
    await _seed_queue(db, videos, channels)
    await _seed_comments(db, videos, scripts)
    await _seed_audit(db)
    await db.commit()
    return {
        "channels": len(channels),
        "patterns": len(patterns),
        "characters": len(characters),
        "environments": len(environments),
        "series": len(series),
        "radar_items": len(radar),
        "scripts": len(scripts),
        "videos": len(videos),
    }


async def reset_all(db: AsyncSession, seed_after: bool = True) -> dict[str, int]:
    from ..database import Base, engine

    await db.rollback()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    if seed_after:
        return await seed_all(db, force=True)
    return {"reset": 1}
