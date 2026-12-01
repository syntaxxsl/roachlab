"""TTS adaptörü — ElevenLabs varsa gerçek, yoksa ücretsiz edge-tts (Türkçe), aksi simülasyon.

Paket 2: edge-tts WordBoundary verisinden otomatik .ass (Advanced SubStation Alpha)
kinetik altyazı dosyası üretir. WordBoundary boş dönerse karakter/süre oranına göre
fallback altyazı üretir.
"""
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


def _fmt_ass_time(seconds: float) -> str:
    """Saniye → h:mm:ss.cc (ASS time format, centiseconds)."""
    if seconds < 0:
        seconds = 0.0
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _build_ass_from_word_boundaries(
    word_boundaries: list[dict[str, Any]],
    text: str,
    duration_sec: float,
    style: dict[str, Any] | None = None,
) -> str:
    """WordBoundary listesinden TikTok/Reels uyumlu .ass üretir.

    Her 2-3 kelimelik kısa parça dinamik olarak akar.
    """
    style = style or {}
    bold_color = style.get("bold_color", "&H0000FFFF")  # sarı
    normal_color = style.get("normal_color", "&H00FFFFFF")  # beyaz
    outline_color = style.get("outline_color", "&H00000000")  # siyah
    font_size = style.get("font_size", 48)

    header = f"""[Script Info]
Title: RoachLab Kinetik Altyazi
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},{normal_color},{normal_color},{outline_color},&H00000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    # WordBoundary verisi yoksa fallback: karakter/süre oranı
    if not word_boundaries:
        words = text.split()
        if not words:
            return header
        total_chars = max(1, sum(len(w) for w in words))
        t = 0.0
        per_char = duration_sec / total_chars
        boundaries: list[dict[str, Any]] = []
        for w in words:
            seg_dur = max(0.15, len(w) * per_char)
            boundaries.append({"text": w, "offset": t, "duration": seg_dur})
            t += seg_dur
        word_boundaries = boundaries

    # 2-3 kelimelik gruplar oluştur
    chunks: list[list[dict[str, Any]]] = []
    group_size = 3
    current: list[dict[str, Any]] = []
    for wb in word_boundaries:
        current.append(wb)
        if len(current) >= group_size:
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)

    events: list[str] = []
    for chunk in chunks:
        if not chunk:
            continue
        start = chunk[0].get("offset", 0.0)
        last = chunk[-1]
        end = last.get("offset", 0.0) + last.get("duration", 0.3)
        if end <= start:
            end = start + 0.3
        # Her kelimeyi ayrı renkli segment olarak göster (son kelime sarı vurgu)
        parts: list[str] = []
        for idx, wb in enumerate(chunk):
            wtext = wb.get("text", "").strip()
            if not wtext:
                continue
            color = bold_color if idx == len(chunk) - 1 else normal_color
            parts.append(f"{{\\c{color}}}\\b1{wtext}\\b0{{\\c{normal_color}}}")
        line_text = " ".join(parts)
        events.append(
            f"Dialogue: 0,{_fmt_ass_time(start)},{_fmt_ass_time(end)},Default,,0,0,0,,{line_text}"
        )

    return header + "\n".join(events) + "\n"


def _split_sentence_into_words(sentence_text: str, start: float, dur: float) -> list[dict[str, Any]]:
    """Bir cümleyi kelimelere bölüp, cümle süresi içinde orantılı zaman damgaları üretir."""
    words = [w for w in sentence_text.split() if w.strip()]
    if not words:
        return []
    total_chars = max(1, sum(len(w) for w in words))
    t = start
    boundaries: list[dict[str, Any]] = []
    for w in words:
        seg_dur = max(0.15, (len(w) / total_chars) * dur)
        boundaries.append({"text": w, "offset": t, "duration": seg_dur})
        t += seg_dur
    return boundaries


async def _edge_tts_synthesize(text: str, voice: str) -> tuple[bytes | None, list[dict[str, Any]]]:
    """edge-tts ile ses + kelime zaman damgalarını toplar.

    edge-tts 7.x 'WordBoundary' yerine 'SentenceBoundary' gönderir (cümle bazlı).
    Bu nedenle cümle içindeki kelimeleri karakter oranına bölerek yaklaşık
    per-word zaman damgası üretilir (fallback stratejisi).
    """
    word_boundaries: list[dict[str, Any]] = []
    try:
        import edge_tts  # type: ignore
    except Exception:
        return None, word_boundaries
    try:
        communicate = edge_tts.Communicate(text, voice)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                chunks.append(chunk["data"])
            elif ctype == "SentenceBoundary":
                # cümle bazlı: offset/duration microseconds, text = tüm cümle
                offset_us = chunk.get("offset", 0)
                duration_us = chunk.get("duration", 0)
                sentence_text = chunk.get("text", "")
                start_s = offset_us / 10_000_000.0
                dur_s = max(0.3, duration_us / 10_000_000.0)
                word_boundaries.extend(_split_sentence_into_words(sentence_text, start_s, dur_s))
        data = b"".join(chunks)
        if not data:
            import tempfile, os
            fd, path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            await communicate.save(path)
            data = Path(path).read_bytes()
            try:
                Path(path).unlink()
            except OSError:
                pass
        return (data if data else None), word_boundaries
    except Exception:
        return None, word_boundaries


async def synthesize(
    text: str,
    voice_profile_id: str = "",
    pace: float = 3.4,
    generate_ass: bool = True,
) -> dict[str, Any]:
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
            pass

    # 2) Ücretsiz edge-tts (Türkçe) — anahtar gerekmez
    voice = _voice_for(voice_profile_id)
    data, word_boundaries = await _edge_tts_synthesize(text, voice)
    if data:
        digest = hashlib.sha1((text + voice).encode()).hexdigest()[:10]
        try:
            VOICE_DIR.mkdir(parents=True, exist_ok=True)
            (VOICE_DIR / f"{digest}.mp3").write_bytes(data)
        except OSError:
            pass
        result: dict[str, Any] = {
            "provider": "edge-tts",
            "voice": voice,
            "voice_profile_id": voice_profile_id or voice,
            "duration_sec": duration,
            "audio_url": f"/media/voice/{digest}.mp3",
            "bytes": len(data),
            "note": "Ücretsiz Microsoft Edge TTS (Türkçe).",
            "word_boundaries": word_boundaries,
        }
        # .ass üret
        if generate_ass:
            ass_path = VOICE_DIR / f"{digest}.ass"
            try:
                ass_content = _build_ass_from_word_boundaries(
                    word_boundaries, text, duration
                )
                ass_path.write_text(ass_content, encoding="utf-8")
                result["ass_url"] = f"/media/voice/{digest}.ass"
            except OSError:
                pass
        return result

    # 3) Simülasyon
    return {
        "provider": "simulated",
        "voice_profile_id": voice_profile_id or "roachlab-tr-lead",
        "duration_sec": duration,
        "audio_url": None,
        "note": "Simülasyon: ses profili hazır, API anahtarı bekleniyor.",
    }
