"""RoachLab v2 — uygulama yapılandırması.

Tüm ayarlar ortam değişkenlerinden okunur. .env dosyası varsa otomatik yüklenir.
"""
from __future__ import annotations

import os
import secrets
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


def _resolve_jwt_secret() -> str:
    """JWT_SECRET verilmişse onu, yoksa kalıcı rastgele bir anahtar üretir.

    Anahtar veritabanı klasöründe (Render'da /var/data) 0600 izinle saklanır;
    böylece yeniden başlatmalarda oturumlar geçerli kalır. Klasör yazılamıyorsa
    süreç ömrü boyunca geçerli rastgele anahtara düşer.
    """
    env_secret = os.getenv("JWT_SECRET", "").strip()
    if len(env_secret) >= 16:
        return env_secret

    sqlite_hint = os.getenv("SQLITE_PATH", "").strip() or os.getenv("DB_PATH", "").strip()
    candidates: list[Path] = []
    if sqlite_hint:
        candidates.append(Path(sqlite_hint).expanduser().parent / ".jwt_secret")
    candidates.append(ROOT_DIR / "data" / ".jwt_secret")

    for path in candidates:
        try:
            if path.exists():
                stored = path.read_text(encoding="utf-8").strip()
                if len(stored) >= 32:
                    return stored
            path.parent.mkdir(parents=True, exist_ok=True)
            generated = secrets.token_urlsafe(48)
            path.write_text(generated, encoding="utf-8")
            try:
                path.chmod(0o600)
            except OSError:
                pass
            return generated
        except OSError:
            continue
    return secrets.token_urlsafe(48)


class Settings:
    app_name: str = "RoachLab v3"
    app_env: str = os.getenv("APP_ENV", "development")
    port: int = int(os.getenv("PORT", "8000"))
    host: str = os.getenv("HOST", "0.0.0.0")

    database_url: str = os.getenv("DATABASE_URL", "").strip()
    _sqlite_path: str = os.getenv("SQLITE_PATH", "").strip() or os.getenv("DB_PATH", "").strip()
    db_path: Path = (
        Path(_sqlite_path).expanduser() if _sqlite_path else ROOT_DIR / "data" / "roachlab.db"
    )

    seed_on_start: bool = _bool(os.getenv("SEED_ON_START"), True)
    simulation_mode: bool = _bool(os.getenv("SIMULATION_MODE"), True)
    purge_seed_on_start: bool = _bool(os.getenv("PURGE_SEED_ON_START"), False)

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    llm_model: str = (os.getenv("OPENAI_MODEL", "").strip() or os.getenv("LLM_MODEL", "").strip() or "llama-3.3-70b-versatile")
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "").strip()
    video_provider: str = os.getenv("VIDEO_PROVIDER", "simulated")
    video_api_key: str = os.getenv("VIDEO_API_KEY", "").strip()
    tiktok_access_token: str = os.getenv("TIKTOK_ACCESS_TOKEN", "").strip()
    tiktok_open_id: str = os.getenv("TIKTOK_OPEN_ID", "").strip()
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    admin_password: str = os.getenv("ADMIN_PASSWORD", "").strip()
    jwt_secret: str = _resolve_jwt_secret()
    token_ttl_hours: int = int(os.getenv("JWT_TTL_HOURS", "") or 12)

    cors_origins: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "https://roachlab-v2.onrender.com,http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if o.strip()
    ]

    @property
    def resolved_database_url(self) -> str:
        url = self.database_url
        if not url:
            return f"sqlite+aiosqlite:///{self.db_path}"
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

    def require_production_secrets(self) -> list[str]:
        """Canlı ortamda zorunlu olan ancak boş bırakılmış env anahtarlarını döndürür."""
        missing: list[str] = []
        if self.app_env == "production":
            if not self.admin_password:
                missing.append("ADMIN_PASSWORD")
            if not self.openai_api_key:
                missing.append("OPENAI_API_KEY")
        return missing


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

if settings.app_env == "production":
    _missing = settings.require_production_secrets()
    if _missing:
        print(
            f"UYARI: Eksik production ortam değişkenleri: {', '.join(_missing)}. "
            "Uygulama sınırlı modda başlayacak (giriş/LLM devre dışı). "
            "Render panelinde tanımlayıp yeniden dağıtın.",
            flush=True,
        )
