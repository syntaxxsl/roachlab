"""Video render adaptörü — gerçek FFmpeg montajı + AI video prompt üretimi.

Gerçek akış:
  1. Senaryodan Kling/Hailuo/PixVerse uyumlu İngilizce 9:16 video promptları üretilir.
  2. Kullanıcı yüklediği .mp4/.mov klipleri (veya varsayılan B-roll) FFmpeg ile 9:16'ye daraltılır.
  3. edge-tts Türkçe sesi FFmpeg ile birleştirilir.
  4. Çıktı: -c:v libx264 -pix_fmt yuv420p -movflags +faststart -c:a aac (mobil/tarayıcı uyumlu).
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import shutil
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select

from ..config import settings
from ..database import SessionLocal
from ..models import CharacterBible, Script, Video
from . import guard_service
from .event_bus import bus

MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", "") or str(settings.db_path.parent / "media"))
CLIPS_DIR = MEDIA_ROOT / "clips"
OUTPUT_DIR = MEDIA_ROOT / "output"
VOICE_DIR = MEDIA_ROOT / "voice"
for _d in (CLIPS_DIR, OUTPUT_DIR, VOICE_DIR):
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

RENDER_STEPS = [
    (10, "Klip dosyaları taranıyor"),
    (25, "TTS seslendirmesi hazırlanıyor"),
    (40, "FFmpeg 9:16 montajı başlatılıyor"),
    (70, "Video kodlanıyor (libx264 / yuv420p / faststart)"),
    (90, "Ses birleştiriliyor (AAC)"),
    (100, "Hazır — yayına uygun"),
]


def _ffmpeg_path() -> str:
    """Sistem ffmpeg veya imageio-ffmpeg binary'sini döndürür."""
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def _character_lock_string(character_descriptions: list[str] | None) -> str:
    """Karakter tanımlarını prompt başına ekler (Kling/Hailuo/PixVerse uyumlu)."""
    if not character_descriptions:
        return ""
    cleaned = [d.strip() for d in character_descriptions if d and d.strip()]
    if not cleaned:
        return ""
    return "CHARACTER LOCK (must remain consistent across all scenes): " + " | ".join(cleaned) + ". "


def _generate_prompts_from_script(script: Script, character_descriptions: list[str] | None = None) -> list[str]:
    """Senaryodan Kling/Hailuo/PixVerse uyumlu İngilizce 9:16 video promptları üretir.

    character_descriptions: CharacterBible.visual_prompt_lock değerleri; her promptun başına
    eklenir ki karakterler tüm sahnelerde tutarlı kalsın.
    """
    title = (script.title or "video").strip()
    hook = (script.hook_0_2s or "").strip()
    shots = script.shots_json or []
    prompts: list[str] = []
    char_lock = _character_lock_string(character_descriptions)

    if shots:
        for i, shot in enumerate(shots[:6]):
            desc = str(shot)[:180] if not isinstance(shot, dict) else str(shot.get("description", shot.get("text", "")))[:180]
            prompts.append(
                f"{char_lock}Cinematic 9:16 vertical video, scene {i + 1}: {desc}. "
                f"Highly detailed, 4K, vertical format, mobile-optimized, "
                f"professional cinematic lighting, engaging visual style. "
                f"Context: {title}. Hook: {hook[:100]}."
            )
    else:
        content_parts = [p.strip() for p in (script.title or "").split(".") if p.strip()][:6] or [title]
        for i, part in enumerate(content_parts):
            prompts.append(
                f"{char_lock}Cinematic 9:16 vertical video, scene {i + 1}: {part[:180]}. "
                f"Highly detailed, 4K, vertical format, mobile-optimized, "
                f"professional cinematic lighting, engaging visual style. "
                f"Context: {title}. Hook: {hook[:100]}."
            )

    return prompts


async def _set_progress(video_id: int, pct: float, note: str) -> None:
    async with SessionLocal() as db:
        video = await db.get(Video, video_id)
        if not video:
            return
        video.render_progress_pct = pct
        video.production_status = "rendering" if pct < 100 else "ready"
        await db.commit()
        title = video.title
    await bus.publish(
        "render.progress",
        {"video_id": video_id, "title": title, "progress": pct, "note": note},
    )


async def _synthesize_tts(text: str, voice_profile_id: str = "") -> tuple[Path | None, Path | None]:
    """edge-tts ile Türkçe MP3 ses + .ass altyazı üretir; (ses_yolu, ass_yolu) döndürür."""
    from .tts_service import synthesize, VOICE_DIR

    result = await synthesize(text, voice_profile_id=voice_profile_id, generate_ass=True)
    audio_path: Path | None = None
    ass_path: Path | None = None
    digest = None
    if result.get("audio_url") and result.get("provider") != "simulated":
        rel = result["audio_url"].lstrip("/")
        # rel = media/voice/<digest>.mp3 -> dosya VOICE_DIR/<digest>.mp3
        parts = rel.split("/")
        if len(parts) >= 2:
            digest = parts[-1].replace(".mp3", "")
            audio_path = VOICE_DIR / f"{digest}.mp3"
    if result.get("ass_url") and digest:
        ass_path = VOICE_DIR / f"{digest}.ass"
    return audio_path, ass_path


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
        raise RuntimeError("FFmpeg işlemi zaman aşımına uğradı (90 saniye).")
    if proc.returncode != 0:
        raise RuntimeError(
            f"FFmpeg hatası (çıkış kodu {proc.returncode}): {stderr.decode(errors='ignore')[:500]}"
        )


async def _scale_to_9x16(input_path: Path, output_path: Path) -> None:
    """Girdi videoyu 9:16 (1080x1920) crop/pad ile uyarlar."""
    await _run_ffmpeg(
        [
            "-y",
            "-i",
            str(input_path),
            "-vf",
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-an",
            str(output_path),
        ]
    )


async def _merge_with_audio(
    video_path: Path,
    audio_path: Path | None,
    output_path: Path,
    ass_path: Path | None = None,
    sfx_paths: list[Path] | None = None,
) -> None:
    """Videoyu (ve opsiyonel ses) son MP4'e birleştirir.

    - ass_path verilirse FFmpeg `ass=` filtresiyle kinetik altyazı burn-in edilir.
    - sfx_paths verilirse FFmpeg amix + adelay ile düşük gain'de karıştırılır.
    """
    sfx_paths = sfx_paths or []
    vf_parts: list[str] = []
    if ass_path and ass_path.exists():
        # FFmpeg ass filter: yol escape
        esc = str(ass_path).replace("\\", "\\\\").replace(":", "\\:")
        vf_parts.append(f"ass={esc}")
    vf = ",".join(vf_parts) if vf_parts else None

    # SFX inputları hazırla
    sfx_inputs: list[str] = []
    for sp in sfx_paths:
        if sp and sp.exists():
            sfx_inputs.append(str(sp))

    if audio_path and audio_path.exists():
        cmd: list[str] = ["-y", "-i", str(video_path), "-i", str(audio_path)]
        for sp in sfx_inputs:
            cmd += ["-i", sp]
        # video filter
        if vf:
            cmd += ["-vf", vf]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        # ses: TTS + SFX amix
        if sfx_inputs:
            # TTS (input 1) + SFX (input 2..) → amix
            inputs_idx = list(range(1, 1 + 1 + len(sfx_inputs)))
            filter_complex = (
                f"[1:a]volume=1.0[tts];"
                + "".join(f"[{i}:a]volume=0.25,adelay=0|0[s{i}];" for i in range(2, 2 + len(sfx_inputs)))
                + f"[tts]" + "".join(f"[s{i}]" for i in range(2, 2 + len(sfx_inputs))) + f"amix=inputs={1 + len(sfx_inputs)}:duration=first:dropout_transition=2[aout]"
            )
            cmd += ["-filter_complex", filter_complex, "-map", "0:v", "-map", "[aout]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]
        cmd += [
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(output_path),
        ]
        await _run_ffmpeg(cmd)
    else:
        cmd = ["-y", "-i", str(video_path)]
        if vf:
            cmd += ["-vf", vf]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(output_path)]
        await _run_ffmpeg(cmd)


async def _compile_clips(clips: list[Path], output_path: Path) -> None:
    """Birden fazla klipi ardışık olarak birleştirir (concat demuxer)."""
    list_file = OUTPUT_DIR / f"concat_{hashlib.sha1(str(output_path).encode()).hexdigest()[:8]}.txt"
    try:
        lines = [f"file '{c.resolve()}'" for c in clips]
        list_file.write_text("\n".join(lines), encoding="utf-8")
        await _run_ffmpeg(
            [
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-an",
                str(output_path),
            ]
        )
    finally:
        try:
            list_file.unlink()
        except OSError:
            pass


async def render_video(video_id: int, kinetic: bool = True, sfx: bool = True) -> None:
    """Arka planda çalışır; gerçek FFmpeg ile 9:16 MP4 üretir. DB + SSE günceller.

    kinetic: Kinetik .ass altyazı burn-in.
    sfx: Otomatik SFX katmanı (amix).
    """
    try:
        if guard_service.kill_switch_cached():
            async with SessionLocal() as db:
                video = await db.get(Video, video_id)
                if video and video.production_status != "published":
                    video.production_status = "paused"
                    await db.commit()
            return

        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if not video:
                return
            script = await db.get(Script, video.script_id) if video.script_id else None
            video.production_status = "rendering"
            video.render_progress_pct = 1
            video.provider_used = "ffmpeg"
            await db.commit()
            title = video.title
            script_text = (script.title or "") + ". " + (script.hook_0_2s or "") if script else ""

        await bus.publish("render.start", {"video_id": video_id, "title": title})

        # 1) Karakter kilidi: Script'teki lead/foil/third karakterlerin
        #    CharacterBible.visual_prompt_lock değerlerini topla.
        character_descriptions: list[str] = []
        if script:
            async with SessionLocal() as db:
                char_ids = [
                    script.lead_character_id,
                    script.foil_character_id,
                    script.third_character_id,
                ]
                for cid in char_ids:
                    if cid:
                        char = await db.get(CharacterBible, cid)
                        if char and char.visual_prompt_lock:
                            character_descriptions.append(char.visual_prompt_lock)

            prompts = _generate_prompts_from_script(script, character_descriptions=character_descriptions)
            async with SessionLocal() as db:
                db_script = await db.get(Script, script.id)
                if db_script:
                    db_script.video_prompt_9x16 = "\n".join(f"{i+1}. {p}" for i, p in enumerate(prompts))
                    await db.commit()

        await _set_progress(video_id, 10, "Klip dosyaları taranıyor")

        # 2) TTS sesi hazırla (+ kinetik .ass altyazı)
        audio_path: Path | None = None
        ass_path: Path | None = None
        if script:
            await _set_progress(video_id, 25, "TTS seslendirmesi hazırlanıyor")
            audio_path, ass_path = await _synthesize_tts(script_text or script.title)
            if not kinetic:
                ass_path = None

        # 3) Klipleri topla
        clips = sorted(CLIPS_DIR.glob("*.mp4")) + sorted(CLIPS_DIR.glob("*.mov")) + sorted(CLIPS_DIR.glob("*.m4v")) + sorted(CLIPS_DIR.glob("*.webm"))
        if not clips:
            # Hiç klip yoksa boş bir test kartı üret
            placeholder = OUTPUT_DIR / f"placeholder_{video_id}.mp4"
            await _run_ffmpeg(
                [
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=black:s=1080x1920:d=15",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    "-an",
                    str(placeholder),
                ]
            )
            clips = [placeholder]

        await _set_progress(video_id, 40, "FFmpeg 9:16 montajı başlatılıyor")

        # 4) Klipleri birleştir ve 9:16'ye çevir
        compiled = OUTPUT_DIR / f"compiled_{video_id}.mp4"
        if len(clips) == 1:
            await _scale_to_9x16(clips[0], compiled)
        else:
            await _compile_clips(clips, compiled)

        await _set_progress(video_id, 70, "Video kodlanıyor (libx264 / yuv420p / faststart)")

        # 5) SFX hazırla (opsiyonel)
        sfx_paths: list[Path] = []
        if sfx:
            try:
                from .sfx_service import ensure_sfx
                for name in ("vine_boom", "switch_click", "whoosh", "slap_thud", "pop"):
                    p = await ensure_sfx(name)
                    if p:
                        sfx_paths.append(p)
            except Exception:
                sfx_paths = []

        # 6) Sesle birleştir, son çıktı (+ kinetik .ass + SFX amix)
        final_output = OUTPUT_DIR / f"{video_id}.mp4"
        await _merge_with_audio(compiled, audio_path, final_output, ass_path=ass_path, sfx_paths=sfx_paths)

        await _set_progress(video_id, 90, "Ses birleştiriliyor (AAC)")

        # 6) Süreyi ölç ve DB'ye kaydet
        duration_sec = 14.0
        try:
            ffprobe = shutil.which("ffprobe") or "ffprobe"
            probe_proc = await asyncio.create_subprocess_exec(
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(final_output),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            probe_out, _ = await probe_proc.communicate()
            duration_sec = float(probe_out.decode().strip())
        except (FileNotFoundError, ValueError, AttributeError, OSError):
            duration_sec = 14.0

        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if video:
                video.production_status = "ready"
                video.render_progress_pct = 100
                video.duration_sec = duration_sec
                video.file_or_preview_url = f"/media/output/{video_id}.mp4"
                video.thumbnail_url = video.file_or_preview_url
                video.estimated_cost_usd = round(0.012 + duration_sec * 0.0042, 4)
                if script:
                    script.status = "ready"
                await db.commit()
                final_title = video.title

        await bus.publish("render.complete", {"video_id": video_id, "title": final_title})
        await bus.publish(
            "video.prompts_ready",
            {"video_id": video_id, "prompts": prompts},
        )
    except Exception as exc:  # pragma: no cover - arka plan güvenliği
        async with SessionLocal() as db:
            video = await db.get(Video, video_id)
            if video:
                video.production_status = "failed"
                await db.commit()
        await bus.publish("render.failed", {"video_id": video_id, "error": str(exc)})


async def build_compilation(channel_id: int | None, series_id: int | None, video_ids: list[int]) -> Video:
    """Hazır 9:16 videoları FFmpeg ile tek 60+ saniyelik derlemeye birleştirir."""
    async with SessionLocal() as db:
        query = select(Video).where(Video.production_status == "ready", Video.is_compilation_60s.is_(False))
        if channel_id:
            query = query.where(Video.channel_id == channel_id)
        if video_ids:
            query = query.where(Video.id.in_(video_ids))
        videos = (await db.execute(query.order_by(Video.created_at.desc()).limit(6))).scalars().all()
        if not videos:
            raise ValueError("Derleme için hazır video bulunamadı.")
        if series_id:
            from ..models import Script

            scripts = (
                await db.execute(select(Script.id).where(Script.series_id == series_id))
            ).scalars().all()
            filtered = [v for v in videos if v.script_id in scripts] or videos
            videos = filtered
        total = round(sum(float(v.duration_sec or 0.0) for v in videos), 1)
        channel = videos[0].channel_id if videos else channel_id
        compilation = Video(
            script_id=None,
            channel_id=channel,
            title=f"Creator Rewards Derlemesi · {len(videos)} bölüm · {int(total)}s",
            duration_sec=max(60.0, total),
            is_compilation_60s=True,
            production_status="rendering",
            render_progress_pct=5,
            provider_used="ffmpeg-compiler",
            estimated_cost_usd=round(sum(float(v.estimated_cost_usd or 0.0) for v in videos) * 0.4, 4),
        )
        db.add(compilation)
        await db.flush()
        compilation.file_or_preview_url = f"/media/output/{compilation.id}.mp4"
        compilation.thumbnail_url = compilation.file_or_preview_url
        await db.commit()
        await db.refresh(compilation)
        comp_id = compilation.id
        comp_title = compilation.title

    await bus.publish("compilation.start", {"video_id": comp_id, "title": comp_title})

    # Gerçek FFmpeg ile dosyaları birleştir
    clip_paths = []
    for v in videos:
        if v.file_or_preview_url:
            p = Path(v.file_or_preview_url.lstrip("/"))
            if p.exists():
                clip_paths.append(p)
    output_path = OUTPUT_DIR / f"comp_{comp_id}.mp4"
    try:
        if clip_paths:
            await _compile_clips(clip_paths, output_path)
        else:
            # Hiç dosya yoksa placeholder
            await _run_ffmpeg(
                [
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=black:s=1080x1920:d=60",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    "-an",
                    str(output_path),
                ]
            )
    except RuntimeError as exc:
        async with SessionLocal() as db:
            video = await db.get(Video, comp_id)
            if video:
                video.production_status = "failed"
                await db.commit()
        await bus.publish("compilation.failed", {"video_id": comp_id, "error": str(exc)})
        raise

    for pct in (25, 52, 78, 100):
        await asyncio.sleep(0.2)
        async with SessionLocal() as db:
            video = await db.get(Video, comp_id)
            if video:
                video.render_progress_pct = float(pct)
                video.production_status = "ready" if pct == 100 else "rendering"
                await db.commit()
        await bus.publish("render.progress", {"video_id": comp_id, "title": comp_title, "progress": pct})

    await bus.publish("compilation.complete", {"video_id": comp_id, "title": comp_title})
    async with SessionLocal() as db:
        video = await db.get(Video, comp_id)
        if video:
            await db.refresh(video)
        return video


def estimate_cost(duration_sec: float | None, provider: str | None = None) -> float:
    provider = provider or settings.video_provider or "simulated"
    base = {"ffmpeg": 0.005, "runway": 0.06, "veo": 0.09, "kling": 0.05}.get(provider, 0.03)
    dur = float(duration_sec or 0.0)
    return round(base + dur * 0.0042, 4)


async def get_video_prompts(video_id: int) -> list[str]:
    """Bir video için üretilmiş AI promptlarını döndürür (script.video_prompt_9x16)."""
    async with SessionLocal() as db:
        video = await db.get(Video, video_id)
        if not video or not video.script_id:
            return []
        script = await db.get(Script, video.script_id)
        if not script or not script.video_prompt_9x16:
            return []
        return [line.strip() for line in script.video_prompt_9x16.split("\n") if line.strip()]
