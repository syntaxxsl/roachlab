"""TTS adaptörü — ElevenLabs varsa gerçek, yoksa ücretsiz edge-tts (Türkçe), aksi simülasyon."""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import Any

import httpx
import os

from ..config import settings


MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", "") or str(settings.db_path.parent / "media"))
VOICE_DIR = MEDIA_ROOT / "voice"


def estimate_duration(text: str, pace: float = 3.4) -> float:
    words = max(1, len((text or "").split()))
    return round(words / max(0.8, pace), 2)


def _voice_for(profile: str) -> str:
    p = (profile or "").lower()
    if "emel" in p or "female" in p or "kadin" in p:
        return "tr-TR-EmelNeural"
    return "tr-TR-AhmetNeural"


async def _edge_tts_synthesize(text: str, voice: str) -> bytes | None:
    try:
        import edge_tts  # type: ignore
    except Exception:
        return None
    try:
        communicate = edge_tts.Communicate(text, voice)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                chunks.append(chunk["data"])
        data = b"".join(chunks)
        if not data:
            # fallback to save() into temp file
            import tempfile, os
            fd, path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            await communicate.save(path)
            data = Path(path).read_bytes()
            try:
                Path(path).unlink()
            except OSError:
                pass
        return data if data else None
    except Exception:
        return None


async def synthesize(text: str, voice_profile_id: str = "", pace: float = 3.4) -> dict[str, Any]:
    duration = estimate_duration(text, pace)
    # 1) ElevenLabs (ücretli, anahtar varsa)
    if settings.elevenlabs_api_key and voice_profile_id:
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
            # düşüş: edge-tts / simülasyon
            pass

    # 2) Ücretsiz edge-tts (Türkçe) — anahtar gerekmez
    voice = _voice_for(voice_profile_id)
    data = await _edge_tts_synthesize(text, voice)
    if data:
        digest = hashlib.sha1((text + voice).encode()).hexdigest()[:10]
        try:
            VOICE_DIR.mkdir(parents=True, exist_ok=True)
            (VOICE_DIR / f"{digest}.mp3").write_bytes(data)
        except OSError:
            pass
        return {
            "provider": "edge-tts",
            "voice": voice,
            "voice_profile_id": voice_profile_id or voice,
            "duration_sec": duration,
            "audio_url": f"/media/voice/{digest}.mp3",
            "bytes": len(data),
            "note": "Ücretsiz Microsoft Edge TTS (Türkçe).",
        }

    # 3) Simülasyon
    return {
        "provider": "simulated",
        "voice_profile_id": voice_profile_id or "roachlab-tr-lead",
        "duration_sec": duration,
        "audio_url": None,
        "note": "Simülasyon: ses profili hazır, API anahtarı bekleniyor.",
    }
