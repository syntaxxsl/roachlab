"""RoachLab v3 — yeni tablolar (asset vault, ilişkiler, haber, sezon, blooper, merch)

Revision ID: 0002_v3_modules
Revises: 0001_initial
Create Date: 2026-12-01

Not: SQLAlchemy modellerinden üretilir; create_all eksik tabloları ekler,
mevcut tabloları bozmaz (SQLite WAL uyumlu).
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002_v3_modules"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from backend import models  # noqa: F401 — modelleri metadata'ya kaydet
    from backend.database import Base

    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    # Yeni tabloları düşür; mevcut veriye dokunma.
    from backend.database import Base

    for table in (
        "merch_items",
        "bloopers",
        "seasonal_events",
        "news_items",
        "character_relationships",
        "asset_vault",
    ):
        try:
            op.drop_table(table)
        except Exception:
            pass
