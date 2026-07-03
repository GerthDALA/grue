from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Base SQLite jetable par test + connexions réinitialisées."""
    from grue import db

    monkeypatch.setenv("GRUE_DB", str(tmp_path / "grue-test.db"))
    monkeypatch.delenv("DEMO_OFFLINE", raising=False)
    monkeypatch.delenv("GRUE_AGENT_FALLBACK", raising=False)
    db.reset_connections()
    yield
    db.reset_connections()


@pytest.fixture
def seeded(isolated_db):
    """Cache amorcé avec le jeu synthétique étiqueté (adresses vitrines)."""
    from grue.seeds import seed_all

    seed_all(with_tiles=True, tile_radius=2)
    yield


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setenv("DEMO_OFFLINE", "1")
    yield


def has_api_key() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


live = pytest.mark.skipif(not has_api_key(), reason="ANTHROPIC_API_KEY absent : tests agents live ignorés")
