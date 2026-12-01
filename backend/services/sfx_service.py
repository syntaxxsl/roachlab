"""Ücretsiz SFX üretici — FFmpeg lavfi (sine/anoisesrc/aevalsrc) ile 5 temel efekt.

Harici ücretli API kullanmaz; üretilen .wav dosyaları /var/data/media/sfx altında önbelleğe alınır.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import shutil
from pathlib import Path
from typing import Any

from ..config import settings

MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", "") or str(settings.db_path.parent / "media"))
SFX_DIR = MEDIA_ROOT / "sfx"
for _d in (SFX_DIR,):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

SFX_DEFINITIONS: dict[str, str] = {
    "vine_boom": "sine=f=55:d=0.6,afade=t=out:st=0.2:d=0.4,volume=0.7",
    "switch_click": "sine=f=1200:d=0.08,volume=0.5",
    "whoosh": "anoisesrc=d=0.4:c=white,lowpass=f=1200,afade=t=in:st=0:d=0.05,afade=t=out:st=0.2:d=0.2,volume=0.4",
    "slap_thud": "sine=f=80:d=0.25,volume=0.8,afade=t=out:st=0.05:d=0.2",
    "pop": "sine=f=660:d=0.12,volume=0.6,afade=t=out:st=0.05:d=0.07",
}


def _ffmpeg_path() -> str:
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


async def _run_ffmpeg(args: list[str]) -> None:
    proc = await asyncio.create_subprocess_exec(
        _ffmpeg_path(),
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=90.0)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise RuntimeError("FFmpeg SFX işlemi zaman aşımına uğradı (90 saniye).")
    if proc.returncode != 0:
        raise RuntimeError(
            f"FFmpeg SFX hatası (çıkış kodu {proc.returncode}): {stderr.decode(errors='ignore')[:300]}"
        )


async def ensure_sfx(name: str) -> Path | None:
    """Verilen SFX'i üret (yoksa) ve yolunu döndür."""
    if name not in SFX_DEFINITIONS:
        return None
    out = SFX_DIR / f"{name}.wav"
    if out.exists():
        return out
    filter_expr = SFX_DEFINITIONS[name]
    try:
        await _run_ffmpeg(
            [
                "-y",
                "-f",
                "lavfi",
                "-i",
                filter_expr,
                "-ar",
                "44100",
                "-ac",
                "2",
                str(out),
            ]
        )
        return out if out.exists() else None
    except Exception:
        return None


async def ensure_all() -> dict[str, Path | None]:
    """Tüm SFX'leri üret ve yollarını döndür."""
    result: dict[str, Path | None] = {}
    for name in SFX_DEFINITIONS:
        result[name] = await ensure_sfx(name)
    return result


def sfx_path(name: str) -> Path | None:
    p = SFX_DIR / f"{name}.wav"
    return p if p.exists() else None


def list_available() -> list[str]:
    return [n for n in SFX_DEFINITIONS if (SFX_DIR / f"{n}.wav").exists()]
