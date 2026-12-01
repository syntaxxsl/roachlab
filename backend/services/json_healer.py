"""Self-Healing JSON Parser.

LLM'ler bazen JSON'u şu şekillerde bozar: markdown fence, tek tırnak, sonda
virgül, kaçırılmamış newline, yarım kalmış parantez. Bu katman onarmayı dener,
olmazsa güvenli bir fallback döndürür — asla exception fırlatmaz.
"""
from __future__ import annotations

import json
import re
from typing import Any


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _extract_object(text: str) -> str | None:
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        return None
    end = max(text.rfind("}"), text.rfind("]"))
    if end <= start:
        return text[start:]
    return text[start : end + 1]


def _repairs(text: str) -> list[str]:
    candidates = [text]
    # tek tırnaklı json anahtarları
    candidates.append(re.sub(r"'([^'\\]*)'(\s*:)", r'"\1"\2', text))
    # sonda kalan virgüller
    candidates.append(re.sub(r",\s*([}\]])", r"\1", text))
    # kontrol karakterleri
    candidates.append(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text))
    # yarım kalan kapanışları tamamla
    fixed = text
    opens = fixed.count("{") - fixed.count("}")
    brackets = fixed.count("[") - fixed.count("]")
    if opens > 0:
        fixed += "}" * opens
    if brackets > 0:
        fixed += "]" * brackets
    candidates.append(fixed)
    return candidates


def heal_json(raw: str | None, fallback: Any = None) -> Any:
    if raw is None:
        return fallback
    if isinstance(raw, (dict, list)):
        return raw
    text = _strip_fences(str(raw))
    for candidate in [text, _extract_object(text) or ""]:
        if not candidate:
            continue
        for repaired in _repairs(candidate):
            try:
                return json.loads(repaired)
            except (json.JSONDecodeError, ValueError):
                continue
    return fallback


def ensure_keys(data: Any, template: dict[str, Any]) -> dict[str, Any]:
    """Eksik anahtarları şablonla doldurur; tip uyuşmazsa şablon değerini korur."""
    if not isinstance(data, dict):
        return dict(template)
    out: dict[str, Any] = {}
    for key, default in template.items():
        value = data.get(key, default)
        if value is None:
            value = default
        if isinstance(default, list) and not isinstance(value, list):
            value = default
        if isinstance(default, dict) and not isinstance(value, dict):
            value = default
        out[key] = value
    # Bilinmeyen ekstra alanlar korunur
    for key, value in data.items():
        if key not in out:
            out[key] = value
    return out
