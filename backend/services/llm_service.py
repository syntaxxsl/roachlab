"""LLM adaptörü — OpenAI uyumlu API varsa onu kullanır, yoksa zengin simülasyon.

Çıktı her zaman JSON'dur ve self-healing parser'dan geçer. Model bozuk JSON
döndürürse veya zaman aşımı olursa simülasyon payload'ına düşer; sistem durmaz.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import random
import re
from typing import Any

import httpx

from ..comedy_data import CAPTIONS, HOOKS, SFX_POOL, pick_hook
from ..config import settings
from .json_healer import ensure_keys, heal_json

PAYLOAD_TEMPLATE: dict[str, Any] = {
    "title": "",
    "hook_0_2s": "",
    "hook_ab_variants_json": [],
    "hook_sharpness_score": 0.0,
    "shots_json": [],
    "words_per_sec_pace": 3.4,
    "sfx_timeline_json": [],
    "subtitle_style_json": {},
    "caption_variants_json": [],
    "video_prompt_9x16": "",
    "interactive_poll_question": "",
    "critic_score": 0.0,
    "critic_feedback": "",
}

DIALOGUE_BANK: dict[str, list[tuple[str, str]]] = {
    "ton_kirilmasi": [
        ("lead", "Bu gece kimse kırıntıya dokunmuyor. Anlaşıldı mı?"),
        ("foil", "Abi ama sen az önce yerdeki makarnayı yedin."),
        ("lead", "O farklıydı. O... stratejik bir makarnaydı."),
        ("third", "Beyler, insan ayakta. Ve terliği ayağında."),
        ("lead", "Sakin. Panik yok. Sadece... koşarak uzaklaşın."),
        ("foil", "Biz zaten kaçıyoruz abi, sen hâlâ konuşuyorsun."),
    ],
    "ters_kose": [
        ("lead", "İnsan görünce kaçacaksın. Kural bir."),
        ("foil", "Abi o bana el sallıyor."),
        ("lead", "Hayır, o terliği kaldırıyor."),
        ("third", "Bence de selam veriyor. Ben gidip sarılacağım."),
        ("lead", "Bu evde tek normal ben kaldım."),
        ("foil", "Sen prizle konuşuyorsun abi."),
    ],
    "sert_cikis": [
        ("lead", "Konuşacak bir şey yok. Ben gidiyorum."),
        ("foil", "Ama abi daha planı anlatmadın?"),
        ("lead", "Plan bitti. Ben de bittim."),
        ("third", "Nereye gidiyorsun, giderin orası?"),
        ("lead", "Herkes nereye gidiyorsa oraya."),
        ("foil", "Abi bu cümle hiçbir şey anlatmadı."),
    ],
    "absurt_ikna": [
        ("lead", "Bak, buzdolabı neden hep aynı sesi çıkarıyor? Tesadüf mü?"),
        ("foil", "Abi motoru var ondan."),
        ("lead", "Motor dediğin şey, insanların bizi izleme cihazı."),
        ("third", "Ben de diyordum, bu ışık neden hep üstümde."),
        ("lead", "Gördün mü? O da onayladı. Kanıt."),
        ("foil", "O senin söylediğini tekrar etti abi."),
    ],
    "kendi_kendini_baltalama": [
        ("lead", "Plan basit: çık, kırıntıyı al, dön. Kimse görmez."),
        ("foil", "Ya insan mutfaktaysa?"),
        ("lead", "İnsan bu saatte uyur. Kesinlikle uyur. Kesin uyur."),
        ("third", "Abi ışık açıldı."),
        ("lead", "Planın ikinci aşaması: panik."),
        ("foil", "Bu da planın parçası mıydı?"),
    ],
    "sahte_jargon": [
        ("lead", "Ekip olarak 'karanlıkta senkronizasyon' moduna geçiyoruz."),
        ("foil", "Abi o ne demek?"),
        ("lead", "Gözlerimizi kapatıp koşacağız."),
        ("third", "Ben bu süreci desteklemiyorum, ama toplantıya katılırım."),
        ("lead", "Toplantı zaten koşarken yapılıyor. Verimlilik."),
        ("foil", "Abi duvara çarptım."),
    ],
    "pasif_agresif": [
        ("lead", "Yok, ben bir şey demiyorum. Çayını iç."),
        ("foil", "Abi çay yok ki."),
        ("lead", "Sorun değil. Ben zaten üç yıldır buradayım."),
        ("third", "Yine mi aynı cümle."),
        ("lead", "Sen bilirsin. Ben sadece kırıntıları topluyorum."),
        ("foil", "Abi kırıntıları sen yiyorsun."),
    ],
    "sessiz_montaj": [
        ("lead", "(sadece bakış)"),
        ("foil", "(göz kırpma)"),
        ("third", "(uzaktan terlik sesi)"),
        ("lead", "(yavaşça geri çekilme)"),
        ("foil", "(masaya çarpma)"),
        ("lead", "(kamera dışına çıkış)"),
    ],
}

CAMERAS = [
    "Aşırı yakın makro, göz hizası",
    "Tezgah seviyesinden geniş açı",
    "Karşı açı, alçak kamera",
    "Yandan takip, sığ alan derinliği",
    "Hızlı zoom-in",
]

SUBTITLE_STYLE = {
    "font": "Plus Jakarta Sans ExtraBold",
    "size_px": 42,
    "color": "#FFFFFF",
    "stroke": "#09090B",
    "highlight_color": "#A3E635",
    "position": "lower-center",
    "safe_bottom_px": 320,
    "karaoke": True,
}


def _rng_for(seed: str) -> random.Random:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:12], 16))


def _beats(duration: int) -> list[tuple[float, float]]:
    d = max(8, min(14, int(duration or 14)))
    marks = [0, 2, round(d * 0.36), round(d * 0.57), round(d * 0.86), d]
    marks = sorted(set(marks))
    if len(marks) < 6:
        marks = [0, 2, 5, 8, 12, 14][: len(marks)]
    return [(float(marks[i]), float(marks[i + 1])) for i in range(len(marks) - 1)]


def simulate_payload(context: dict[str, Any]) -> dict[str, Any]:
    seed = f"{context.get('seed_input','')}|{context.get('series_title','')}|{context.get('pattern_slug','')}"
    rng = _rng_for(seed)
    pattern = context.get("pattern_slug") or "ton_kirilmasi"
    idea = context.get("seed_input") or "Bıyıklı, buzdolabı altında kayıp bir kırıntı bulur."
    lead = context.get("lead_name") or "Bıyıklı Huysuz Kıdemli"
    foil = context.get("foil_name") or "Şaşkın Çömez"
    third = context.get("third_name") or "Gözlüklü Komplocu"
    environment = context.get("environment_name") or "Gece Yarısı Mutfak Tezgahı"
    hook = pick_hook(pattern, rng)
    duration = int(context.get("target_duration_sec") or 14)
    beats = _beats(duration)
    bank = DIALOGUE_BANK.get(pattern) or DIALOGUE_BANK["ton_kirilmasi"]
    titles = {
        "ton_kirilmasi": "Sakin Bir Gece (İki Saniye Sürdü)",
        "ters_kose": "Terliğe Sarılan Böcek",
        "sert_cikis": "Toplantıyı Bırakan Kıdemli",
        "absurt_ikna": "Buzdolabı Aslında Bizi İzliyor",
        "kendi_kendini_baltalama": "Kusursuz Plan: Panik Dahil",
        "sahte_jargon": "Karanlıkta Senkronizasyon Toplantısı",
        "pasif_agresif": "Çayını İç, Ben Bir Şey Demiyorum",
        "sessiz_montaj": "Sessiz Montaj: Terlik Sesi",
    }
    title_base = context.get("series_title")
    title = titles.get(pattern, "Tezgah Altı Protokolü")
    if title_base and rng.random() > 0.45:
        title = f"{title_base}: {title}"

    chars = [lead, foil, third]
    shots: list[dict[str, Any]] = []
    for idx, (start, end) in enumerate(beats):
        speaker, line = bank[idx % len(bank)]
        camera = CAMERAS[idx % len(CAMERAS)]
        action_map = [
            f"{environment} karanlıkta açılır; {lead} antenlerini temizler, kamera ona yaklaşır.",
            f"{foil} sahneye girer, elinde bulduğu bir kırıntı vardır. {lead} ona şüpheyle bakar.",
            f"{third} yandan fısıldayarak katılır. Arka planda insan gölgesi geçer.",
            f"Gerginlik yükselir; {lead} absürt bir açıklama yapar, ikisi de donar.",
            "Terlik sesi / priz cızırtısı yükselir. Kamera hızlıca yüzlerde gezinir.",
            "Kapanış: karakterler donar, altyazı ekranın altına düşer, loop'a hazır final.",
        ]
        speaker_name = {"lead": lead, "foil": foil, "third": third, "all": "Ekip"}[speaker]
        shots.append(
            {
                "index": idx,
                "start_sec": start,
                "end_sec": end,
                "label": f"{int(start)}–{int(end)}s",
                "camera": camera,
                "action": action_map[idx % len(action_map)],
                "dialogue": line,
                "speaker": speaker_name,
                "sfx": SFX_POOL[idx % len(SFX_POOL)]["name"],
                "on_screen_text": line if not line.startswith("(") else "",
                "character": speaker_name,
            }
        )
    shots[0]["dialogue"] = hook
    shots[0]["on_screen_text"] = hook
    shots[0]["speaker"] = lead

    hook_variants = [
        {"id": "A", "hook": hook, "score": round(7.4 + rng.random() * 1.6, 1), "angle": "merak"},
        {
            "id": "B",
            "hook": rng.choice([h for h in HOOKS[pattern] if h != hook] or HOOKS[pattern]),
            "score": round(7.0 + rng.random() * 2.0, 1),
            "angle": "ters köşe",
        },
        {
            "id": "C",
            "hook": f"Bu videoyu izlemeyi bırakamayacaksın. Neden mi? {idea.split('.')[0]}.",
            "score": round(6.4 + rng.random() * 1.8, 1),
            "angle": "doğrudan iddia",
        },
    ]
    hook_score = max(v["score"] for v in hook_variants[:2])
    sfx = [
        {"at_sec": 0.4, "name": SFX_POOL[0]["name"], "label": SFX_POOL[0]["label"], "layer": "ambient"},
        {"at_sec": round(duration * 0.4, 1), "name": SFX_POOL[4]["name"], "label": SFX_POOL[4]["label"], "layer": "accent"},
        {"at_sec": round(duration * 0.82, 1), "name": SFX_POOL[1]["name"], "label": SFX_POOL[1]["label"], "layer": "punch"},
        {"at_sec": float(max(0, duration - 1)), "name": SFX_POOL[3]["name"], "label": SFX_POOL[3]["label"], "layer": "loop"},
    ]
    captions = [
        {"text": rng.choice(CAPTIONS), "angle": "merak"},
        {"text": f"{environment} sakinleri bu gece çok konuşacak.", "angle": "seri bağlantısı"},
        {"text": "Bıyıklı haklı mı? Yorumlarda tartışın 👇", "angle": "yorum tuzağı"},
    ]
    if context.get("lore_hint"):
        shots[3]["dialogue"] = f"{shots[3]['dialogue']} ({context['lore_hint']})"

    prompt = (
        f"9:16 dikey sinematik makro komedi, {environment}, antropomorfik hamamböceği karakterler, "
        f"{lead} önde, {foil} arkada, {third} yanda; gece yarısı ışıklandırması, "
        "A24 belgesel estetiği ile absürt komedi karışımı, altyazı güvenli alanı korunmuş, "
        "yüksek detay, 35mm makro lens, gerçekçi doku, hareket bulanıklığı yok."
    )
    return {
        "title": title,
        "seed_input": idea,
        "hook_0_2s": hook,
        "hook_ab_variants_json": hook_variants,
        "hook_sharpness_score": round(hook_score, 1),
        "shots_json": shots,
        "target_duration_sec": duration,
        "words_per_sec_pace": round(rng.uniform(2.9, 4.2), 1),
        "sfx_timeline_json": sfx,
        "subtitle_style_json": SUBTITLE_STYLE,
        "caption_variants_json": captions,
        "video_prompt_9x16": prompt,
        "interactive_poll_question": rng.choice(
            [
                "Bıyıklı mı haklı, Komplocu mu?",
                "Bu kırıntı yenir mi?",
                "Terlik sesi duyunca ne yapıyorsun?",
                "Sıradaki bölüm hangi mekan olsun?",
            ]
        ),
    }


async def _call_openai(messages: list[dict[str, str]]) -> str | None:
    if not settings.openai_api_key:
        return None
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.85,
        "response_format": {"type": "json_object"},
        "max_tokens": 2400,
    }
    headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                f"{settings.openai_base_url}/chat/completions", json=payload, headers=headers
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    except Exception:
        return None


async def generate_script_payload(context: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Senaryo payload'ı üretir. İkinci dönüş değeri kaynağı belirtir: llm | simulation."""
    fallback = simulate_payload(context)
    if not settings.openai_api_key:
        return fallback, "simulation"

    system = (
        "Sen RoachLab adlı Türkçe dikey komedi stüdyosunun baş senaristisin. "
        "9:16, 8-14 saniyelik, hamamböceği/mini-dünya komedi skeçleri yazıyorsun. "
        "Kurallar: ilk 1.5 saniyede kanca; selamlama yasak; her karede tek replik; "
        "final ilk kareye loop yapacak. Sadece geçerli JSON döndür."
    )
    user = {
        "gorev": "Yeni bölüm senaryosu üret",
        "fikir": context.get("seed_input"),
        "seri": context.get("series_title"),
        "kalip": context.get("pattern_slug"),
        "mekan": context.get("environment_name"),
        "karakterler": {
            "lead": context.get("lead_name"),
            "foil": context.get("foil_name"),
            "third": context.get("third_name"),
        },
        "lore_gecmisi": context.get("lore_context", []),
        "sure_sn": context.get("target_duration_sec", 14),
        "json_semasi": {
            "title": "string",
            "hook_0_2s": "string",
            "hook_ab_variants_json": [{"id": "A", "hook": "string", "score": 8.4, "angle": "string"}],
            "hook_sharpness_score": "1-10",
            "shots_json": [
                {
                    "start_sec": 0,
                    "end_sec": 2,
                    "camera": "string",
                    "action": "string",
                    "dialogue": "string",
                    "speaker": "string",
                    "sfx": "string",
                    "on_screen_text": "string",
                }
            ],
            "words_per_sec_pace": 3.4,
            "sfx_timeline_json": [{"at_sec": 0.4, "name": "string", "label": "string", "layer": "string"}],
            "subtitle_style_json": {"font": "string", "highlight_color": "#A3E635", "position": "lower-center"},
            "caption_variants_json": [{"text": "string", "angle": "string"}],
            "video_prompt_9x16": "string",
            "interactive_poll_question": "string",
        },
    }
    raw = await _call_openai(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        ]
    )
    healed = heal_json(raw, fallback=None)
    if not isinstance(healed, dict):
        return fallback, "simulation"
    merged = ensure_keys(healed, fallback)
    # Zorunlu alanlar boşsa simülasyondan tamamla
    if not merged.get("shots_json") or not merged.get("hook_0_2s"):
        return fallback, "simulation"
    if not merged.get("title"):
        merged["title"] = fallback["title"]
    return merged, "llm"


async def sharpen_hooks(context: dict[str, Any], current_hook: str, count: int = 3) -> list[dict[str, Any]]:
    fallback = [
        {"id": chr(65 + i), "hook": h, "score": round(7.6 + i * 0.5, 1), "angle": "keskin açılış"}
        for i, h in enumerate(
            __import__("backend.comedy_data", fromlist=["HOOKS"]).HOOKS.get(
                context.get("pattern_slug", "ton_kirilmasi"), []
            )[:count]
        )
    ] or [
        {"id": "A", "hook": current_hook, "score": 7.0, "angle": "mevcut"},
    ]
    if not settings.openai_api_key:
        return fallback[:count]
    prompt = (
        f"Şu açılış kancasını iyileştir: '{current_hook}'. 9:16 komedi, ilk 1.5 saniye. "
        f"{count} alternatif üret. JSON: {{\"hooks\":[{{\"hook\":\"...\",\"score\":8.5,\"angle\":\"...\"}}]}}"
    )
    raw = await _call_openai(
        [
            {"role": "system", "content": "Kısa, çarpıcı Türkçe kanca yazarısın. Sadece JSON döndür."},
            {"role": "user", "content": prompt},
        ]
    )
    data = heal_json(raw, fallback=None)
    if isinstance(data, dict) and isinstance(data.get("hooks"), list) and data["hooks"]:
        return [
            {
                "id": chr(65 + i),
                "hook": str(item.get("hook", current_hook)),
                "score": float(item.get("score", 8.0)),
                "angle": str(item.get("angle", "keskin")),
            }
            for i, item in enumerate(data["hooks"][:count])
            if isinstance(item, dict)
        ]
    return fallback[:count]


def count_words(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))
