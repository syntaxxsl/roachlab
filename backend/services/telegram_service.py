"""Telegram Cep Komutanı köprüsü.

Token varsa gerçek Bot API, yoksa simülasyon logu. Onay aksiyonları inline
klavye olarak gönderilir: [Onayla] [Kancayı Değiştir] [Yedek Havuza At].
"""
from __future__ import annotations

from typing import Any

import httpx

from ..config import settings
from .event_bus import bus

APPROVAL_KEYBOARD = {
    "inline_keyboard": [
        [
            {"text": "✅ Onayla", "callback_data": "approve:{schedule_id}"},
            {"text": "🎣 Kancayı Değiştir", "callback_data": "hook:{schedule_id}"},
            {"text": "🗄 Yedek Havuza At", "callback_data": "backup:{schedule_id}"},
        ]
    ]
}


async def send_message(text: str, schedule_id: int | None = None, with_actions: bool = False) -> dict[str, Any]:
    reply_markup = None
    if with_actions and schedule_id is not None:
        reply_markup = {
            "inline_keyboard": [
                [
                    {"text": "✅ Onayla", "callback_data": f"approve:{schedule_id}"},
                    {"text": "🎣 Kancayı Değiştir", "callback_data": f"hook:{schedule_id}"},
                    {"text": "🗄 Yedek Havuza At", "callback_data": f"backup:{schedule_id}"},
                ]
            ]
        }
    result: dict[str, Any]
    if settings.telegram_bot_token and settings.telegram_chat_id:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                    json={
                        "chat_id": settings.telegram_chat_id,
                        "text": text,
                        "parse_mode": "HTML",
                        "reply_markup": reply_markup,
                    },
                )
                response.raise_for_status()
                data = response.json()
                result = {"ok": True, "provider": "telegram", "message_id": data.get("result", {}).get("message_id")}
        except Exception as exc:
            result = {"ok": False, "provider": "telegram", "error": str(exc)[:240]}
    else:
        result = {"ok": True, "provider": "simulated", "note": "Simülasyon: token yok, bildirim loglandı."}
    await bus.publish("telegram.sent", {"text": text, "with_actions": with_actions, **result})
    return result


async def notify_script_ready(script_title: str, schedule_id: int | None = None, channel: str = "RoachLab TR") -> dict[str, Any]:
    text = (
        "🪳 <b>RoachLab · Yeni bölüm hazır</b>\n"
        f"<b>{script_title}</b>\n"
        f"Kanal: {channel}\n"
        "Yayın için onay bekliyor."
    )
    return await send_message(text, schedule_id=schedule_id, with_actions=True)


async def notify_dead_letter(title: str, error: str) -> dict[str, Any]:
    return await send_message(
        "⚠️ <b>Dead-Letter</b>\n"
        f"<b>{title}</b>\n"
        f"Hata: {error[:300]}\n"
        "Kuyruk sayfasından manuel retry deneyin."
    )
