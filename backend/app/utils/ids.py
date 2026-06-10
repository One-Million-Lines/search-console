"""ID helpers (kept minimal; primary keys are DB auto-increment integers)."""
from __future__ import annotations

import secrets


def token(prefix: str = "id") -> str:
    """Return a short random token with a prefix (used for export filenames)."""
    return f"{prefix}_{secrets.token_hex(5)}"
