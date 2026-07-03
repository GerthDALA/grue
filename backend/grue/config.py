"""Configuration du backend Grue (variables d'environnement)."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _env_flag(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    """Resolved at instantiation so tests can override the environment."""

    def __init__(self) -> None:
        self.db_path = Path(os.environ.get("GRUE_DB", str(BACKEND_DIR / "data" / "grue.db")))
        # DEMO_OFFLINE=1 : le cache est la seule source ; tout cache-miss échoue bruyamment.
        self.demo_offline = _env_flag("DEMO_OFFLINE")
        self.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        self.agent_model = os.environ.get("GRUE_MODEL", "claude-sonnet-4-6")
        # GRUE_AGENT_FALLBACK=template : sans clé API, notice/verdict sont assemblés
        # depuis des gabarits déterministes (jamais silencieux : marqués comme tels).
        self.agent_fallback = os.environ.get("GRUE_AGENT_FALLBACK", "").strip().lower()
        self.ban_url = os.environ.get("GRUE_BAN_URL", "https://api-adresse.data.gouv.fr/search/")
        self.apicarto_url = os.environ.get("GRUE_APICARTO_URL", "https://apicarto.ign.fr/api")
        self.wmts_url = os.environ.get(
            "GRUE_WMTS_URL", "https://data.geopf.fr/wmts"
        )
        self.request_timeout = float(os.environ.get("GRUE_HTTP_TIMEOUT", "10"))

    @property
    def agents_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


def get_settings() -> Settings:
    return Settings()
