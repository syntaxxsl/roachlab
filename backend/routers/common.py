"""Router yardımcıları."""
from __future__ import annotations

from typing import Any

from sqlalchemy import inspect


def row(obj: Any, exclude: set[str] | None = None) -> dict[str, Any]:
    if obj is None:
        return {}
    exclude = exclude or set()
    return {
        c.key: getattr(obj, c.key)
        for c in inspect(obj).mapper.column_attrs
        if c.key not in exclude
    }


def rows(items: list[Any], exclude: set[str] | None = None) -> list[dict[str, Any]]:
    return [row(i, exclude) for i in items]
