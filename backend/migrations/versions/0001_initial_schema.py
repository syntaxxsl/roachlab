"""Başlangıç şeması — 13 tablo (baseline snapshot)

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-01

Not: Şema SQLAlchemy modellerinden (backend/models.py) üretilir; böylece
migration ile create_all her zaman aynı kaynağı kullanır. Sonraki
değişiklikler `alembic revision --autogenerate` ile eklenmelidir.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from backend import models  # noqa: F401 — modelleri metadata'ya kaydet
    from backend.database import Base

    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    from backend.database import Base

    Base.metadata.drop_all(bind=op.get_bind())
