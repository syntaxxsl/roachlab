"""Giriş / oturum uçları — tek kullanıcılı JWT kimlik doğrulaması."""
from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..security import create_access_token, login_throttle, verify_password
from ..services.audit import log_action

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=256)


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/login")
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    client = _client_key(request)
    if login_throttle.blocked(client):
        raise HTTPException(429, "Çok fazla hatalı deneme. 1 dakika sonra tekrar deneyin.")

    if not verify_password(payload.password):
        login_throttle.register_failure(client)
        raise HTTPException(401, "Parola hatalı. Tekrar deneyin.")

    login_throttle.reset(client)
    token, expires_at = create_access_token()
    await log_action(db, "auth.login", "session", None, {"client": client})
    await db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": max(0, expires_at - int(time.time())),
        "expires_at": datetime.fromtimestamp(expires_at, timezone.utc).isoformat(),
        "user": {"subject": "operator", "role": "admin", "mode": "single-user"},
    }


@router.get("/me")
async def me(request: Request):
    user = getattr(request.state, "user", None) or {}
    expires_at = user.get("exp")
    return {
        "authenticated": True,
        "subject": user.get("sub", "operator"),
        "role": "admin",
        "mode": "single-user",
        "expires_at": (
            datetime.fromtimestamp(int(expires_at), timezone.utc).isoformat() if expires_at else None
        ),
        "password_from_env": bool(settings.admin_password),
    }


@router.post("/logout")
async def logout():
    # JWT durumsuzdur; istemci token'ı siler.
    return {"ok": True, "message": "Oturum kapatıldı."}
