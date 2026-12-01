"""Compliance Guard — riskli kelimeleri yumuşatır, shadowban riskini hesaplar."""
from __future__ import annotations

import re
from typing import Any

from ..comedy_data import RISKY_WORDS

_CENSOR = "[sfx: bip]"


def scan_text(text: str) -> dict[str, Any]:
    found: list[dict[str, str]] = []
    cleaned = text or ""
    for word, reason in RISKY_WORDS.items():
        pattern = re.compile(rf"\b{re.escape(word)}\w*", re.IGNORECASE)

        def repl(match: re.Match[str]) -> str:
            found.append({"word": match.group(0), "reason": reason})
            return _CENSOR

        cleaned = pattern.sub(repl, cleaned)
    status = "clean" if not found else "censored"
    return {
        "status": status,
        "found": found,
        "cleaned_text": cleaned,
        "notes": (
            "Riskli ifade bulunmadı."
            if not found
            else f"{len(found)} riskli ifade sansürlendi: " + ", ".join(f["word"] for f in found)
        ),
    }


def scan_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Senaryo payload'ının metin alanlarını tarar, temizlenmiş kopya döndürür."""
    clone = {**payload}
    issues: list[dict[str, str]] = []
    total = 0
    fields = ("title", "hook_0_2s", "video_prompt_9x16", "critic_feedback")
    for field in fields:
        value = clone.get(field)
        if isinstance(value, str) and value:
            result = scan_text(value)
            clone[field] = result["cleaned_text"]
            issues.extend(result["found"])
            total += len(result["found"])
    for shot in clone.get("shots_json") or []:
        if isinstance(shot, dict) and isinstance(shot.get("dialogue"), str):
            result = scan_text(shot["dialogue"])
            shot["dialogue"] = result["cleaned_text"]
            issues.extend(result["found"])
            total += len(result["found"])
    for variant in clone.get("caption_variants_json") or []:
        if isinstance(variant, dict) and isinstance(variant.get("text"), str):
            result = scan_text(variant["text"])
            variant["text"] = result["cleaned_text"]
            issues.extend(result["found"])
            total += len(result["found"])
    meta = {
        "status": "clean" if total == 0 else "censored",
        "notes": "Riskli ifade yok." if total == 0 else f"{total} ifade sansürlendi.",
        "issues": issues,
    }
    return clone, meta


def shadowban_risk(views_series: list[int], base: float = 8.0) -> tuple[float, str | None]:
    """Son 5 videoda ani düşüş varsa risk skorunu yükselt."""
    series = [v for v in views_series if v is not None]
    if len(series) < 3:
        return round(base, 1), None
    recent = series[-5:]
    drops = 0
    for prev, cur in zip(recent, recent[1:]):
        if prev > 0 and cur < prev * 0.45:
            drops += 1
    if drops >= 2:
        score = min(96.0, base + 18 * drops)
        return round(score, 1), "Son videolarda ani izlenme düşüşü: shadowban riski yüksek. Paylaşım sıklığını düşürün."
    if drops == 1:
        return round(min(85.0, base + 9), 1), "Tek videoda sert düşüş var, izlemeye devam edin."
    return round(max(4.0, base - 2), 1), None
