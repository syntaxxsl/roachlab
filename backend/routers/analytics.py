"""Algoritma, ROI ve öğrenme motoru uçları."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Channel, CommentInsight, Script, TikTokMetric, Video
from ..schemas import CommentCreate, WinnerMultiplierRequest
from ..services import guard_service, scheduler_service, studio_service
from ..services.audit import log_action
from ..services.event_bus import bus
from .common import row, rows

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

WINDOWS = ["1h", "6h", "24h", "72h"]
WEEKDAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
HOURS = [0, 3, 6, 9, 12, 15, 18, 21]


@router.get("")
async def get_analytics(channel_id: int | None = None, db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    videos = list((await db.execute(select(Video))).scalars().all())
    if channel_id:
        videos = [v for v in videos if v.channel_id == channel_id]
    video_ids = {v.id for v in videos}
    scripts = list((await db.execute(select(Script))).scalars().all())
    comments = list((await db.execute(select(CommentInsight).order_by(CommentInsight.likes_count.desc()))).scalars().all())
    channels = {c.id: c for c in (await db.execute(select(Channel))).scalars().all()}
    metrics = list(
        (await db.execute(select(TikTokMetric).order_by(TikTokMetric.recorded_at.asc()))).scalars().all()
    )
    metrics = [m for m in metrics if m.video_id in video_ids]
    video_map = {v.id: v for v in videos}
    snapshot_map: dict[tuple[int, str], TikTokMetric] = {}
    latest_map: dict[int, TikTokMetric] = {}
    for m in metrics:
        if m.video_id:
            snapshot_map[(m.video_id, m.snapshot_window)] = m
            latest_map[m.video_id] = m

    window_summary = []
    for window in WINDOWS:
        rows_ = [snapshot_map[(vid, window)] for vid in video_ids if (vid, window) in snapshot_map]
        window_summary.append(
            {
                "window": window,
                "videos": len(rows_),
                "views": sum(r.views for r in rows_),
                "likes": sum(r.likes for r in rows_),
                "comments": sum(r.comments for r in rows_),
                "shares": sum(r.shares for r in rows_),
                "avg_completion": round(sum(r.completion_rate for r in rows_) / len(rows_), 1) if rows_ else 0,
                "avg_momentum": round(sum(r.momentum_score for r in rows_) / len(rows_), 2) if rows_ else 0,
                "revenue": round(sum(r.estimated_revenue_usd for r in rows_), 4),
            }
        )

    total_views = sum(m.views for m in latest_map.values())
    total_cost = sum(v.estimated_cost_usd for v in videos)
    total_revenue = sum(m.estimated_revenue_usd for m in latest_map.values())
    roi = {
        "total_views": total_views,
        "total_cost_usd": round(total_cost, 4),
        "total_revenue_usd": round(total_revenue, 2),
        "cost_per_1k": round((total_cost / total_views * 1000) if total_views else 0, 3),
        "revenue_per_1k": round((total_revenue / total_views * 1000) if total_views else 0, 3),
        "roi_multiple": round((total_revenue / total_cost) if total_cost else 0, 2),
        "avg_cpm": round((total_revenue / max(1, total_views) * 1000), 3),
    }

    # Gün × Saat ısı haritası — yayın hacmine göre modellenmiş sinyal
    seed_number = int(hashlib.sha256(str(sorted(video_ids)).encode()).hexdigest()[:8], 16)
    base = max(1, total_views // 24)
    heatmap = []
    for d, day in enumerate(WEEKDAYS):
        for h_index, hour in enumerate(HOURS):
            hour_curve = [0.55, 0.35, 0.4, 0.7, 1.0, 1.25, 1.6, 1.35][h_index]
            day_curve = [0.9, 0.85, 0.95, 1.0, 1.15, 1.3, 1.2][d]
            jitter = 0.65 + ((seed_number >> ((d * 8 + h_index) % 24)) & 7) / 10
            value = int(base * hour_curve * day_curve * jitter / 4)
            heatmap.append({"day": day, "day_index": d, "hour": hour, "value": value})
    best_cell = max(heatmap, key=lambda c: c["value"])

    retention = []
    for video in videos:
        metric = latest_map.get(video.id)
        if not metric:
            continue
        script = next((s for s in scripts if s.id == video.script_id), None)
        retention.append(
            {
                "video_id": video.id,
                "title": video.title,
                "channel": channels[video.channel_id].name if video.channel_id in channels else "—",
                "retention_drop_second": metric.retention_drop_second,
                "completion_rate": metric.completion_rate,
                "loop_rate": metric.loop_rate,
                "views": metric.views,
                "insight": (
                    "İlk 2 saniyede düşüş var — kanca zayıf."
                    if metric.retention_drop_second <= 2.5
                    else "Orta bölümde tempo düşüyor; SFX ekleyin."
                    if metric.retention_drop_second <= 7
                    else "Finalde kopuyor; loop bağlantısını güçlendirin."
                ),
                "hook": script.hook_0_2s if script else "",
            }
        )
    retention.sort(key=lambda x: x["retention_drop_second"])

    ab_tests = []
    for script in scripts:
        variants = script.hook_ab_variants_json or []
        if not isinstance(variants, list) or not variants:
            continue
        best = max(variants, key=lambda v: float(v.get("score", 0)) if isinstance(v, dict) else 0)
        ab_tests.append(
            {
                "script_id": script.id,
                "title": script.title,
                "status": script.status,
                "critic_score": script.critic_score,
                "variants": variants,
                "winner": best,
                "uplift": round(float(best.get("score", 0)) - min(float(v.get("score", 0)) for v in variants if isinstance(v, dict)), 1)
                if variants
                else 0,
            }
        )
    ab_tests.sort(key=lambda x: float(x["winner"].get("score", 0)), reverse=True)

    comment_out = []
    for comment in comments:
        video = video_map.get(comment.video_id)
        if channel_id and video and video.channel_id != channel_id:
            continue
        comment_out.append(
            {
                **row(comment),
                "video_title": video.title if video else None,
                "video_id": comment.video_id,
            }
        )
    tag_summary: dict[str, int] = {}
    for c in comment_out:
        tag_summary[c["tag"]] = tag_summary.get(c["tag"], 0) + 1

    winner_videos = []
    for video in videos:
        metric = latest_map.get(video.id)
        if metric and metric.is_winner_candidate:
            winner_videos.append(
                {
                    "video_id": video.id,
                    "title": video.title,
                    "views": metric.views,
                    "momentum_score": metric.momentum_score,
                    "completion_rate": metric.completion_rate,
                    "estimated_revenue_usd": metric.estimated_revenue_usd,
                    "channel": channels[video.channel_id].name if video.channel_id in channels else "—",
                    "tiktok_video_url": video.tiktok_video_url,
                }
            )
    winner_videos.sort(key=lambda x: x["momentum_score"], reverse=True)

    daily = []
    for offset in range(6, -1, -1):
        day = (now - timedelta(days=offset)).date()
        views = 0
        for m in metrics:
            if m.recorded_at.date() == day and m.snapshot_window in {"1h", "6h"}:
                views += m.views
        daily.append({"date": day.isoformat(), "label": day.strftime("%d.%m"), "views": views})

    poll_questions = [
        {"script_id": s.id, "question": s.interactive_poll_question, "title": s.title}
        for s in scripts
        if s.interactive_poll_question
    ][:6]

    return {
        "windows": window_summary,
        "roi": roi,
        "heatmap": heatmap,
        "heatmap_peak": best_cell,
        "retention": retention,
        "ab_tests": ab_tests[:10],
        "comments": comment_out[:30],
        "comment_tags": tag_summary,
        "winners": winner_videos,
        "daily_views": daily,
        "poll_questions": poll_questions,
        "metrics_table": [
            {
                "video_id": v.id,
                "title": v.title,
                "channel": channels[v.channel_id].name if v.channel_id in channels else "—",
                "windows": {
                    w: {
                        "views": snapshot_map[(v.id, w)].views,
                        "momentum": snapshot_map[(v.id, w)].momentum_score,
                        "completion": snapshot_map[(v.id, w)].completion_rate,
                    }
                    for w in WINDOWS
                    if (v.id, w) in snapshot_map
                },
                "latest": row(latest_map[v.id]) if v.id in latest_map else None,
            }
            for v in videos
        ],
    }


@router.post("/sync")
async def sync_metrics(db: AsyncSession = Depends(get_db)):
    """Manuel metrik senkronu — zamanlayıcıyı beklemeden canlı veri çeker."""
    await scheduler_service.sync_metrics()
    await log_action(db, "metrics.sync", "metrics", None, {"source": "manual"})
    await db.commit()
    await bus.publish("metrics.synced", {"source": "manual"})
    return {"ok": True, "message": "Metrikler senkronize edildi."}


@router.post("/comments")
async def create_comment(payload: CommentCreate, db: AsyncSession = Depends(get_db)):
    comment = CommentInsight(**payload.model_dump())
    db.add(comment)
    await db.flush()
    await log_action(db, "comment.create", "comment", comment.id, {"tag": comment.tag})
    await db.commit()
    await db.refresh(comment)
    await bus.publish("comment.created", {"comment_id": comment.id})
    return row(comment)


@router.patch("/comments/{comment_id}")
async def update_comment(comment_id: int, tag: str, db: AsyncSession = Depends(get_db)):
    comment = await db.get(CommentInsight, comment_id)
    if not comment:
        raise HTTPException(404, "Yorum bulunamadı")
    comment.tag = tag
    await db.commit()
    return row(comment)


@router.post("/winner-multiplier")
async def winner_multiplier(payload: WinnerMultiplierRequest, db: AsyncSession = Depends(get_db)):
    video = await db.get(Video, payload.video_id)
    if not video:
        raise HTTPException(404, "Video bulunamadı")
    await guard_service.assert_generation_allowed(
        db, action="kazanan çoğaltma", estimated_cost_usd=guard_service.SCRIPT_COST_USD
    )
    try:
        script = await studio_service.create_winner_variant(
            db,
            video_id=payload.video_id,
            mode=payload.mode,
            target_channel_id=payload.target_channel_id,
            comment_id=payload.comment_id,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {
        "ok": True,
        "script": row(script),
        "message": {
            "sequel": "Devam bölümü üretildi.",
            "reply": "Yoruma yanıt videosu üretildi.",
            "localize": "Global kanal için kültürel çeviri üretildi.",
        }[payload.mode],
    }
