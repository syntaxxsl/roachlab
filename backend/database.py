"""Async veritabanı katmanı.

- SQLite için WAL modu, busy_timeout ve foreign_keys açılır.
- DATABASE_URL ile PostgreSQL'e tek satırda geçiş desteklenir.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings


class Base(DeclarativeBase):
    pass


def _ensure_sqlite_dir() -> None:
    url = settings.resolved_database_url
    if url.startswith("sqlite+aiosqlite:///"):
        raw = url.removeprefix("sqlite+aiosqlite:///")
        if raw and raw != ":memory:":
            Path(raw).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir()

engine = create_async_engine(
    settings.resolved_database_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if settings.is_sqlite else {},
)

if settings.is_sqlite:

    @event.listens_for(engine.sync_engine, "connect")
    def _sqlite_pragmas(dbapi_connection, _record):  # pragma: no cover - sürücü seviyesi
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    from . import models  # noqa: F401 — tabloları kaydet

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("DATABASE: tablolar oluşturuldu/kontrol edildi", flush=True)
    except Exception as e:
        print(f"DATABASE: tablo oluşturma hatası (devam ediliyor): {type(e).__name__}: {e}", flush=True)

    if settings.is_sqlite:
        try:
            async with engine.connect() as conn:
                await conn.execute(text("PRAGMA journal_mode=WAL"))
        except Exception as e:
            print(f"DATABASE: WAL pragma hatası (devam ediliyor): {type(e).__name__}: {e}", flush=True)

    # Alembic migration otomatik çalıştır (varsa)
    try:
        from alembic import command
        from alembic.config import Config
        import os as _os

        alembic_cfg_path = ROOT_DIR / "backend" / "migrations" / "alembic.ini"
        if alembic_cfg_path.exists():
            alembic_cfg = Config(str(alembic_cfg_path))
            alembic_cfg.set_main_option("script_location", str(ROOT_DIR / "backend" / "migrations"))
            command.upgrade(alembic_cfg, "head")
            print("DATABASE: Alembic migration tamamlandı", flush=True)
        else:
            print("DATABASE: alembic.ini bulunamadı, migration atlandı", flush=True)
    except Exception as e:
        print(f"DATABASE: Alembic migration hatası (devam ediliyor): {type(e).__name__}: {e}", flush=True)


async def drop_all() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
