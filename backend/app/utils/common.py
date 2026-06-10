"""Small shared helpers for time and JSON (de)serialization."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any


def now() -> datetime:
    """Return current UTC time (naive, matching model defaults)."""
    return datetime.utcnow()


def dumps(value: Any) -> str:
    """Serialize a value to a compact JSON string (safe for None)."""
    return json.dumps(value if value is not None else None, ensure_ascii=False)


def loads(text: str | None, default: Any = None) -> Any:
    """Deserialize a JSON string, returning ``default`` on any error."""
    if not text:
        return default
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return default
