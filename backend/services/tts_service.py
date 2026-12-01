"""TTS adaptörü — ElevenLabs varsa gerçek, yoksa simülasyon."""
from __future__ import annotations

import hashlib
from typing import Any

import httpx

from ..config import settings


def estimate_duration(text: str, pace: float = 3.4) -> float:
    words = max(1, len((text or "").split()))
    return round(words / max(0.8, pace), 2)


async def synthesize(text: str, voice_profile_id: str = "", pace: float = 3.4) -> dict[str, Any]:
    duration = estimate_duration(text, pace)
    if not settings.elevenlabs_api_key or not voice_profile_id:
        return {
            "provider": "simulated",
            "voice_profile_id": voice_profile_id or "roachlab-tr-lead",
            "duration_sec": duration,
            "audio_url": None,
            "note": "Simülasyon: ses profili hazır, API anahtarı bekleniyor.",
        }
    try:
        async with httpx.AsyncClient(timeout=40.0) as client:
            response = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_profile_id}",
                headers={"xi-api-key": settings.elevenlabs_api_key},
                json={"text": text, "model_id": "eleven_multilingual_v2"},
            )
            response.raise_for_status()
            digest = hashlib.sha1(text.encode()).hexdigest()[:10]
            return {
                "provider": "elevenlabs",
                "voice_profile_id": voice_profile_id,
                "duration_sec": duration,
                "audio_url": f"/media/voice/{digest}.mp3",
                "bytes": len(response.content),
            }
    except Exception as exc:
        return {
            "provider": "simulated",
            "voice_profile_id": voice_profile_id,
            "duration_sec": duration,
            "audio_url": None,
            "error": str(exc)[:200],
        }
