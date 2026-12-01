"""RoachLab v2 — uygulama yapılandırması.

Tüm ayarlar ortam değişkenlerinden okunur. .env dosyası varsa otomatik yüklenir.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"

load_dotenv(ROOT_DIR / ".env")


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    app_name: str = "RoachLab v2"
    app_env: str = os.getenv("APP_ENV", "development")
    port: int = int(os.getenv("PORT", "8000"))
    host: str = os.getenv("HOST", "0.0.0.0")

    database_url: str = os.getenv("DATABASE_URL", "").strip()
    # SQLITE_PATH birincil; DB_PATH kısayolu da kabul edilir (Render diskinde).
    _sqlite_path: str = os.getenv("SQLITE_PATH", "").strip() or os.getenv("DB_PATH", "").strip()
    db_path: Path = (
        Path(_sqlite_path).expanduser() if _sqlite_path else ROOT_DIR / "data" / "roachlab.db"
    )

    seed_on_start: bool = _bool(os.getenv("SEED_ON_START"), True)
    simulation_mode: bool = _bool(os.getenv("SIMULATION_MODE"), True)

    # Harici servis anahtarları (boşsa simülasyon devreye girer)
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "").strip()
    video_provider: str = os.getenv("VIDEO_PROVIDER", "simulated")
    video_api_key: str = os.getenv("VIDEO_API_KEY", "").strip()
    tiktok_access_token: str = os.getenv("TIKTOK_ACCESS_TOKEN", "").strip()
    tiktok_open_id: str = os.getenv("TIKTOK_OPEN_ID", "").strip()
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    cors_origins: list[str] = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if o.strip()
    ]

    @property
    def resolved_database_url(self) -> str:
        """DATABASE_URL verilmişse onu kullan; yoksa WAL destekli SQLite."""
        url = self.database_url
        if not url:
            return f"sqlite+aiosqlite:///{self.db_path}"
        # Render bazen postgres:// verir, SQLAlchemy async sürücüsüne çevir
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("sqlite:///") and not url.startswith("sqlite+aiosqlite:///"):
            url = url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.resolved_database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
