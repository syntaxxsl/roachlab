"""Audit log yardımcıları."""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ..models import AuditLog


async def log_action(
    db: AsyncSession,
    action: str,
    entity_type: str = "",
    entity_id: str | int | None = None,
    detail: Any = "",
    actor: str = "operator",
) -> None:
    if not isinstance(detail, str):
        try:
            detail = json.dumps(detail, ensure_ascii=False)
        except (TypeError, ValueError):
            detail = str(detail)
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            detail=detail[:4000],
        )
    )
