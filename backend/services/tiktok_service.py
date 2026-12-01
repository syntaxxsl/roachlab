"""TikTok Content Posting adaptörü.

Token varsa gerçek API'ye gider; yoksa güvenli simülasyon döndürür.
"""
from __future__ import annotations

import uuid
from typing import Any

import httpx

from ..config import settings
from . import guard_service


async def publish_video(video_payload: dict[str, Any]) -> dict[str, Any]:
    """video_payload: title, video_url, privacy_level, duration_sec."""
    # Son savunma hattı: hangi katman çağırırsa çağırsın kill switch yayını keser.
    if guard_service.kill_switch_cached():
        return {
            "ok": False,
            "provider": "blocked",
            "error": "Acil durdurma aktif — TikTok yayını engellendi.",
        }
    if settings.tiktok_access_token and video_payload.get("video_url", "").startswith("http"):
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(
                    "https://open.tiktokapis.com/v2/post/publish/video/init/",
                    headers={
                        "Authorization": f"Bearer {settings.tiktok_access_token}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "post_info": {
                            "title": video_payload.get("title", "RoachLab"),
                            "privacy_level": video_payload.get("privacy_level", "SELF_ONLY"),
                            "disable_comment": False,
                        },
                        "source_info": {
                            "source": "PULL_FROM_URL",
                            "video_url": video_payload["video_url"],
                        },
                    },
                )
                response.raise_for_status()
                data = response.json().get("data", {})
                publish_id = data.get("publish_id", str(uuid.uuid4()))
                return {
                    "ok": True,
                    "provider": "tiktok_api",
                    "publish_id": publish_id,
                    "video_url": f"https://www.tiktok.com/@roachlab/video/{publish_id}",
                }
        except Exception as exc:
            if not settings.simulation_mode:
                return {"ok": False, "provider": "tiktok_api", "error": str(exc)[:300]}
    publish_id = f"sim_{uuid.uuid4().hex[:14]}"
    return {
        "ok": True,
        "provider": "simulated",
        "publish_id": publish_id,
        "video_url": f"https://www.tiktok.com/@roachlab/video/{publish_id}",
        "note": "Simülasyon modu: token girilince gerçek TikTok API kullanılır.",
    }


async def fetch_metrics(video_id: str) -> dict[str, Any]:
    """Gerçek token yoksa boş döner; metrik motoru simülasyonla besler."""
    if not settings.tiktok_access_token:
        return {"provider": "simulated", "metrics": None}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://open.tiktokapis.com/v2/video/query/",
                headers={"Authorization": f"Bearer {settings.tiktok_access_token}"},
                json={
                    "filters": {"video_ids": [video_id]},
                    "fields": ["id", "view_count", "like_count", "comment_count", "share_count"],
                },
            )
            response.raise_for_status()
            data = response.json().get("data", {}).get("videos", [])
            return {"provider": "tiktok_api", "metrics": data[0] if data else None}
    except Exception as exc:
        return {"provider": "tiktok_api", "metrics": None, "error": str(exc)[:200]}
