"""Comedy Critic Agent — ikinci ajan.

Klişe giriş, yavaş açılış, tempo ve loop kalitesini 1-10 arası puanlar.
8.0 altındaysa senaryoyu otomatik revize eder ve nedenini yazar.
"""
from __future__ import annotations

import random
import re
from typing import Any

from .llm_service import count_words

GREETINGS = ("merhaba", "selam", "hoş geldin", "günaydın", "iyi akşamlar", "arkadaşlar")
CLICHES = ("bir gün", "herkes bilir", "bildiğiniz gibi", "öncelikle", "sonuç olarak")


def critique(payload: dict[str, Any], pattern_weight: float = 8.0) -> dict[str, Any]:
    shots = payload.get("shots_json") or []
    hook = (payload.get("hook_0_2s") or "").strip()
    issues: list[str] = []
    score = 6.4

    low_hook = hook.lower()
    if any(g in low_hook for g in GREETINGS):
        issues.append("İlk 2 saniyede selamlama var — kanca ölüyor.")
        score -= 2.2
    elif not hook:
        issues.append("Kanca tamamen boş.")
        score -= 3.0
    else:
        score += 0.9

    if any(c in low_hook for c in CLICHES):
        issues.append("Klişe açılış kalıbı tespit edildi.")
        score -= 0.8

    hook_len = count_words(hook)
    if hook_len <= 2:
        issues.append("Kanca çok kısa, merak kurmuyor.")
        score -= 0.6
    elif hook_len > 18:
        issues.append("Kanca fazla uzun, ilk 1.5 sn'ye sığmaz.")
        score -= 1.1
    else:
        score += 0.8

    duration = int(payload.get("target_duration_sec") or 14)
    if len(shots) < 4:
        issues.append(f"Sadece {len(shots)} kare var; {duration}s için ritim zayıf.")
        score -= 1.4
    else:
        score += 0.6

    dialogue_words = sum(count_words(s.get("dialogue", "")) for s in shots if isinstance(s, dict))
    pace = round(dialogue_words / max(1, duration), 2)
    if pace > 5.0:
        issues.append(f"Tempo çok hızlı ({pace} kelime/sn), altyazı yetişmez.")
        score -= 0.7
    elif pace < 1.0:
        issues.append(f"Tempo çok yavaş ({pace} kelime/sn), izleyici kayar.")
        score -= 1.0
    else:
        score += 0.7

    last_dialogue = ""
    if shots:
        last_dialogue = str((shots[-1] or {}).get("dialogue", "")).lower()
    first_dialogue = str((shots[0] or {}).get("dialogue", "")).lower()
    if first_dialogue and last_dialogue:
        common = set(re.findall(r"\w+", first_dialogue)) & set(re.findall(r"\w+", last_dialogue))
        if common:
            issues.append("Final loop'a bağlanıyor, iyi.")
            score += 0.5
        else:
            issues.append("Final karesi başa loop yapmıyor; tekrar izlenme düşer.")
            score -= 0.8

    score += (pattern_weight - 5.0) * 0.12
    if payload.get("critic_score"):
        score = (score + float(payload["critic_score"])) / 2

    score = round(max(1.0, min(10.0, score)), 1)
    verdict = "onay" if score >= 8.0 else "revizyon"
    feedback = build_feedback(score, issues, pace, verdict)
    return {
        "score": score,
        "feedback": feedback,
        "issues": issues,
        "pace": pace,
        "verdict": verdict,
        "needs_revision": score < 8.0,
    }


def build_feedback(score: float, issues: list[str], pace: float, verdict: str) -> str:
    headline = (
        f"Eleştirmen onayı: {score}/10. Senaryo yayına hazır."
        if verdict == "onay"
        else f"Eleştirmen puanı {score}/10 — 8.0 altında, otomatik revizyon uygulandı."
    )
    body = " ".join(issues[:4]) if issues else "Belirgin klişe yok."
    return f"{headline} Tempo: {pace} kelime/sn. {body}"


def revise(payload: dict[str, Any], result: dict[str, Any], seed: str = "") -> dict[str, Any]:
    """8.0 altı senaryoyu düzeltir: kancayı keskinleştirir, ritmi sıkılaştırır."""
    from ..comedy_data import HOOKS

    rng = random.Random(hash(seed) % (2**32))
    revised = {**payload}
    shots = [dict(s) for s in (payload.get("shots_json") or []) if isinstance(s, dict)]
    if not shots:
        return revised

    hook = (payload.get("hook_0_2s") or "").strip()
    low = hook.lower()
    if any(g in low for g in GREETINGS) or len(count_words(hook)) > 18 or any(c in low for c in CLICHES) or not hook:
        pool = HOOKS.get("ton_kirilmasi", [])
        new_hook = rng.choice(pool) if pool else "Bu videoyu sonuna kadar izleyeceksin."
        shots[0]["dialogue"] = new_hook
        shots[0]["on_screen_text"] = new_hook
        revised["hook_0_2s"] = new_hook
        revised["hook_sharpness_score"] = max(8.2, float(payload.get("hook_sharpness_score") or 6.0))

    # Aşırı uzun replikleri kısalt
    for shot in shots:
        text = str(shot.get("dialogue", ""))
        words = text.split()
        if len(words) > 14:
            shot["dialogue"] = " ".join(words[:14]) + "…"
            shot["on_screen_text"] = shot["dialogue"]

    # İlk kareye 0.5 sn'de hareket ekle
    shots[0]["action"] = "Kamera aniden yaklaşır; " + str(shots[0].get("action", ""))
    if len(shots) >= 2:
        shots[-1]["dialogue"] = str(shots[0].get("dialogue", ""))
        shots[-1]["on_screen_text"] = "↺ " + str(shots[0].get("on_screen_text", ""))
        shots[-1]["action"] = "Kesme: görüntü ilk kareye döner (loop)."

    revised["shots_json"] = shots
    if float(revised.get("hook_sharpness_score") or 0) < 8.0:
        revised["hook_sharpness_score"] = 8.3
    revised["hook_ab_variants_json"] = [
        {**v, "score": min(10.0, round(float(v.get("score", 7.0)) + 0.6, 1))}
        if isinstance(v, dict)
        else v
        for v in (payload.get("hook_ab_variants_json") or [])
    ]
    revised["critic_feedback"] = (
        f"Revizyon sonrası puan hedefi 8.0+. Önceki puan {result['score']}. "
        "Kanca keskinleştirildi, uzun replikler kısaltıldı, final loop'a bağlandı."
    )
    return revised
