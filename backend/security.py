"""Tek kullanıcılı JWT kimlik doğrulaması.

- HS256 imzalı, bağımlılık gerektirmeyen JWT üretimi/doğrulaması.
- Parola `ADMIN_PASSWORD` ortam değişkeninden gelir (varsayılan: roachlab2026).
- `/api/health` ve `/api/auth/login` dışındaki tüm `/api/*` uçları korunur.
- SSE (EventSource) başlık gönderemediği için `/api/events` token'ı
  `?token=` sorgu parametresiyle de kabul eder.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from .config import settings

PUBLIC_PATHS = {"/api/health", "/api/auth/login"}
PUBLIC_PREFIXES = ("/api/public/",)
QUERY_TOKEN_PATHS = {"/api/events"}
ISSUER = "roachlab"


# ------------------------------------------------------------------ yardımcılar
def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _sign(message: bytes) -> str:
    return _b64encode(hmac.new(settings.jwt_secret.encode("utf-8"), message, hashlib.sha256).digest())


# ------------------------------------------------------------------ token
def create_access_token(subject: str = "operator", ttl_seconds: int | None = None) -> tuple[str, int]:
    """Yeni JWT üretir; (token, bitiş zamanı unix) döner."""
    ttl = ttl_seconds if ttl_seconds is not None else max(300, settings.token_ttl_hours * 3600)
    now = int(time.time())
    expires_at = now + ttl
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "iss": ISSUER,
        "iat": now,
        "exp": expires_at,
        "jti": secrets.token_hex(8),
    }
    segments = [
        _b64encode(json.dumps(header, separators=(",", ":")).encode("utf-8")),
        _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
    ]
    signing_input = ".".join(segments).encode("utf-8")
    return ".".join([*segments, _sign(signing_input)]), expires_at


def decode_access_token(token: str | None) -> dict[str, Any] | None:
    """Token geçerliyse payload'ı, aksi halde None döner."""
    if not token or not isinstance(token, str):
        return None
    parts = token.strip().split(".")
    if len(parts) != 3:
        return None
    signing_input = f"{parts[0]}.{parts[1]}".encode("utf-8")
    if not hmac.compare_digest(_sign(signing_input), parts[2]):
        return None
    try:
        payload = json.loads(_b64decode(parts[1]))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    try:
        if int(payload.get("exp", 0)) <= int(time.time()):
            return None
    except (TypeError, ValueError):
        return None
    if payload.get("iss") != ISSUER:
        return None
    return payload


def verify_password(password: str | None) -> bool:
    """Sabit zamanlı parola karşılaştırması."""
    return hmac.compare_digest((password or "").encode("utf-8"), settings.admin_password.encode("utf-8"))


# ------------------------------------------------------------------ giriş denemesi sınırı
class LoginThrottle:
    """Basit bellek içi kaba kuvvet koruması: 60 saniyede 8 hatalı deneme."""

    def __init__(self, max_attempts: int = 8, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._attempts: dict[str, list[float]] = {}

    def _recent(self, key: str, now: float) -> list[float]:
        attempts = [t for t in self._attempts.get(key, []) if now - t < self.window]
        self._attempts[key] = attempts
        return attempts

    def blocked(self, key: str) -> bool:
        return len(self._recent(key, time.time())) >= self.max_attempts

    def register_failure(self, key: str) -> None:
        now = time.time()
        self._attempts[key] = [*self._recent(key, now), now][-self.max_attempts :]

    def reset(self, key: str) -> None:
        self._attempts.pop(key, None)


login_throttle = LoginThrottle()


# ------------------------------------------------------------------ ASGI middleware
def _unauthorized_headers() -> list[tuple[bytes, bytes]]:
    return [
        (b"content-type", b"application/json; charset=utf-8"),
        (b"www-authenticate", b'Bearer realm="roachlab"'),
        (b"cache-control", b"no-store"),
    ]


async def _send_unauthorized(send, detail: str) -> None:
    body = json.dumps({"detail": detail}, ensure_ascii=False).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": 401,
            "headers": _unauthorized_headers(),
        }
    )
    await send({"type": "http.response.body", "body": body})


def _header_token(scope: dict[str, Any]) -> str | None:
    for raw_name, raw_value in scope.get("headers", []):
        if raw_name.lower() == b"authorization":
            value = raw_value.decode("latin-1").strip()
            if value.lower().startswith("bearer "):
                return value[7:].strip()
            return value or None
    return None


def _query_token(scope: dict[str, Any], path: str) -> str | None:
    if path not in QUERY_TOKEN_PATHS:
        return None
    query = scope.get("query_string", b"").decode("latin-1")
    for chunk in query.split("&"):
        key, _, value = chunk.partition("=")
        if key == "token" and value:
            return value
    return None


class RateLimitMiddleware:
    """Basit IP-bazlı hız sınırlaması: her IP için dakikada max_requests istek.

    Path prefix'e göre gruplanır (ör. /api/videos:* tek bir kovalıkta sayılır).
    """

    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.app = app
        self.max_requests = max_requests
        self.window = window_seconds
        self._hits: dict[str, list[float]] = {}

    def _key(self, scope: dict[str, Any]) -> str:
        client = scope.get("client")
        ip = client[0] if client else "unknown"
        path = scope.get("path", "")
        parts = path.strip("/").split("/")
        prefix = parts[1] if len(parts) > 1 else "root"
        return f"{ip}:{prefix}"

    def _recent(self, key: str, now: float) -> list[float]:
        hits = [t for t in self._hits.get(key, []) if now - t < self.window]
        self._hits[key] = hits
        return hits

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        key = self._key(scope)
        now = time.time()
        if len(self._recent(key, now)) >= self.max_requests:
            body = json.dumps({"detail": "Çok fazla istek. Lütfen daha sonra tekrar deneyin."}, ensure_ascii=False).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": 429,
                    "headers": [(b"content-type", b"application/json; charset=utf-8")],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        self._hits.setdefault(key, []).append(now)
        return await self.app(scope, receive, send)


class JWTAuthMiddleware:
    """Tüm `/api/*` isteklerini JWT ile koruyan saf ASGI katmanı.

    Saf ASGI olması SSE akışını tamponlamadan geçirmesini sağlar.
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        path = scope.get("path", "")
        method = scope.get("method", "GET")

        if method == "OPTIONS" or not path.startswith("/api") or path in PUBLIC_PATHS or any(path.startswith(p) for p in PUBLIC_PREFIXES):
            return await self.app(scope, receive, send)

        token = _header_token(scope) or _query_token(scope, path)
        payload = decode_access_token(token)
        if payload is None:
            return await _send_unauthorized(send, "Kimlik doğrulama gerekli. Lütfen giriş yapın.")

        scope.setdefault("state", {})["user"] = payload
        return await self.app(scope, receive, send)
