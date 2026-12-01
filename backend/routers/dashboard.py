"""Komuta Merkezi verileri."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import (
    AuditLog,
    Channel,
    CommentInsight,
    ScheduleQueueItem,
    Script,
    TikTokMetric,
    Video,
)
from ..services import compliance_service
from .common import row, rows

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _tz(value):
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


@router.get("")
async def get_dashboard(channel_id: int | None = None, db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    channels = list((await db.execute(select(Channel).order_by(Channel.id))).scalars().all())
    channel = next((c for c in channels if c.id == channel_id), channels[0] if channels else None)

    scripts = list((await db.execute(select(Script))).scalars().all())
    videos = list((await db.execute(select(Video))).scalars().all())
    video_map = {v.id: v for v in videos}
    channel_map = {c.id: c for c in channels}
    metrics = list(
        (await db.execute(select(TikTokMetric).order_by(TikTokMetric.recorded_at.asc()))).scalars().all()
    )
    latest: dict[int, TikTokMetric] = {}
    snapshots: dict[tuple[int, str], TikTokMetric] = {}
    for metric in metrics:
        if metric.video_id:
            latest[metric.video_id] = metric
            snapshots[(metric.video_id, metric.snapshot_window)] = metric

    published = [v for v in videos if v.production_status == "published"]
    total_views = sum((latest.get(v.id).views if latest.get(v.id) else 0) for v in videos)
    total_likes = sum((latest.get(v.id).likes if latest.get(v.id) else 0) for v in videos)
    total_comments = sum((latest.get(v.id).comments if latest.get(v.id) else 0) for v in videos)
    revenue = sum((latest.get(v.id).estimated_revenue_usd if latest.get(v.id) else 0) for v in videos)
    total_cost = sum(v.estimated_cost_usd for v in videos)
    winners = [v for v in videos if (latest.get(v.id) and latest[v.id].is_winner_candidate)]

    queue = list(
        (await db.execute(select(ScheduleQueueItem).order_by(ScheduleQueueItem.scheduled_for.asc()))).scalars().all()
    )
    upcoming = [
        item
        for item in queue
        if item.status in {"queued", "awaiting_approval"}
        and (_tz(item.scheduled_for) is None or _tz(item.scheduled_for) >= now)
    ][:6]
    intended = [
        item for item in queue if item.status in {"queued", "awaiting_approval", "uploading"}
    ]
    next_item = upcoming[0] if upcoming else (intended[0] if intended else None)
    backup_count = len([v for v in videos if v.is_backup_pool])
    dead_letters = len([i for i in queue if i.status == "dead_letter"])

    window_key = channel.id if channel else None
    risk_views = [
        m.views
        for m in metrics
        if m.video_id
        and video_map.get(m.video_id)
        and (window_key is None or video_map[m.video_id].channel_id == window_key)
        and m.snapshot_window == "live_sync"
    ][-5:]
    risk_score, risk_warning = compliance_service.shadowban_risk(risk_views, channel.shadowban_risk_score if channel else 8.0)

    published_week = [
        v for v in published if v.published_at and (now - (v.published_at if v.published_at.tzinfo else v.published_at.replace(tzinfo=timezone.utc))) < timedelta(days=7)
    ]
    avg_critic = round(sum(s.critic_score for s in scripts) / len(scripts), 1) if scripts else 0
    avg_completion = round(
        sum((latest.get(v.id).completion_rate if latest.get(v.id) else 0) for v in videos)
        / max(1, len([v for v in videos if latest.get(v.id)])),
        1,
    )

    pipeline = {
        "idea": len([s for s in scripts if s.status == "idea"]),
        "draft": len([s for s in scripts if s.status == "draft"]),
        "critic_approved": len([s for s in scripts if s.status == "critic_approved"]),
        "ready": len([s for s in scripts if s.status == "ready"]),
        "archived": len([s for s in scripts if s.status == "archived"]),
    }

    # Kanal bazlı toplam görüntülenme
    channel_stats: dict[int, dict] = {}
    for v in videos:
        cid = v.channel_id or 0
        bucket = channel_stats.setdefault(
            cid,
            {"channel_id": cid, "name": channel_map[cid].name if cid in channel_map else "—", "views": 0, "videos": 0, "revenue": 0.0},
        )
        bucket["videos"] += 1
        if latest.get(v.id):
            bucket["views"] += latest[v.id].views
            bucket["revenue"] += latest[v.id].estimated_revenue_usd

    # 7 günlük izlenme serisi (yayın tarihine göre)
    spark = []
    for day_offset in range(6, -1, -1):
        day = (now - timedelta(days=day_offset)).date()
        day_views = 0
        for v in published:
            published_at = v.published_at
            if not published_at:
                continue
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            if published_at.date() == day:
                metric = snapshots.get((v.id, "24h")) or latest.get(v.id)
                if metric:
                    day_views += metric.views
        spark.append({"date": day.isoformat(), "label": day.strftime("%d.%m"), "views": day_views})

    upcoming_out = []
    for item in upcoming:
        video = video_map.get(item.video_id) if item.video_id else None
        upcoming_out.append(
            {
                **row(item),
                "video_title": video.title if video else "—",
                "channel_name": channel_map[item.channel_id].name if item.channel_id in channel_map else "—",
                "duration_sec": video.duration_sec if video else 0,
            }
        )
    next_out = None
    if next_item:
        video = video_map.get(next_item.video_id) if next_item.video_id else None
        next_out = {
            **row(next_item),
            "video_title": video.title if video else "—",
            "channel_name": channel_map[next_item.channel_id].name if next_item.channel_id in channel_map else "—",
        }

    recent_activity = list(
        (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(10))).scalars().all()
    )
    comments = list((await db.execute(select(CommentInsight))).scalars().all())

    return {
        "channel": row(channel) if channel else None,
        "channels": rows(channels),
        "kpis": {
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "published_total": len(published),
            "published_week": len(published_week),
            "backlog": len(intended),
            "backup_pool": backup_count,
            "winner_candidates": len(winners),
            "dead_letters": dead_letters,
            "avg_critic": avg_critic,
            "avg_completion": avg_completion,
            "total_cost_usd": round(total_cost, 4),
            "estimated_revenue_usd": round(revenue, 2),
            "cost_per_1k_views": round((total_cost / total_views * 1000) if total_views else 0, 3),
            "revenue_per_1k_views": round((revenue / total_views * 1000) if total_views else 0, 3),
            "roi_multiple": round((revenue / total_cost) if total_cost else 0, 2),
            "shadowban_risk_score": risk_score,
            "shadowban_warning": risk_warning,
            "pipeline": pipeline,
            "comments_mined": len(comments),
        },
        "next_publish": next_out,
        "upcoming": upcoming_out,
        "channel_stats": sorted(channel_stats.values(), key=lambda x: x["views"], reverse=True),
        "sparkline": spark,
        "activity": rows(recent_activity),
        "queue_status_counts": {
            status: len([i for i in queue if i.status == status])
            for status in ["awaiting_approval", "queued", "uploading", "published", "failed", "dead_letter", "cancelled"]
        },
    }
