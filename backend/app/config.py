"""Application configuration loaded from environment / .env file.

Uses pydantic-settings so every value can be overridden via environment variables
or a local ``.env`` file. All sensitive values (API keys, credential paths) are kept
local to the machine, matching the local-first open-source design of OrganicLoop.
"""
from __future__ import annotations

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Attributes are populated from environment variables / ``.env``. Convenience
    ``@property`` accessors derive list/path values from raw string settings.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8091
    APP_DATA_DIR: str = "./data"
    APP_DB_URL: str = "sqlite:///./data/organicloop.db"
    APP_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- LLM (OpenAI-compatible, via litellm) ---
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = ""
    LLM_TEMPERATURE: float = 0.4
    LLM_MAX_TOKENS: int = 2000

    # --- Google Search Console ---
    GSC_CREDENTIALS_FILE: str = ""
    GSC_TOKEN_FILE: str = "./data/gsc_token.json"

    # --- Images ---
    IMAGE_PROVIDER: str = "none"
    IMAGE_MODEL: str = "dall-e-3"

    # --- Crawler ---
    CRAWLER_USER_AGENT: str = "OrganicLoopBot/0.1 (+https://github.com/organicloop)"
    CRAWLER_MAX_PAGES: int = 100
    CRAWLER_MAX_DEPTH: int = 2
    CRAWLER_TIMEOUT: int = 15

    # ------------------------------------------------------------------ helpers
    @property
    def cors_origins(self) -> list[str]:
        """Return CORS origins as a list parsed from the comma-separated setting."""
        return [o.strip() for o in self.APP_CORS_ORIGINS.split(",") if o.strip()]

    @property
    def data_dir(self) -> str:
        """Absolute path to the data directory (created on startup)."""
        return os.path.abspath(self.APP_DATA_DIR)

    @property
    def images_dir(self) -> str:
        return os.path.join(self.data_dir, "images")

    @property
    def exports_dir(self) -> str:
        return os.path.join(self.data_dir, "exports")

    @property
    def logs_dir(self) -> str:
        return os.path.join(self.data_dir, "logs")

    @property
    def llm_enabled(self) -> bool:
        """True when a real LLM key is configured; otherwise heuristic mode is used."""
        return bool(self.LLM_API_KEY.strip())


settings = Settings()
