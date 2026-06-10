"""Database engine and session helpers (SQLite via SQLModel).

Mirrors the sibling ``book-scanner`` convention: a single module-level engine, an
``init_db`` that creates all tables, and a ``get_session`` FastAPI dependency.
"""
from __future__ import annotations

import os

from sqlmodel import Session, SQLModel, create_engine

from .config import settings

# Ensure the directory that will hold the SQLite file exists before connecting.
_db_path = settings.APP_DB_URL.replace("sqlite:///", "")
os.makedirs(os.path.dirname(_db_path) or ".", exist_ok=True)

engine = create_engine(
    settings.APP_DB_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)


def init_db() -> None:
    """Create all tables. Imports models for side-effect registration."""
    from . import models  # noqa: F401  (registers SQLModel tables)

    SQLModel.metadata.create_all(engine)


def get_session():
    """FastAPI dependency yielding a database session."""
    with Session(engine) as session:
        yield session
