PY := backend/.venv/bin/python
UV := uv

.PHONY: install dev test preload seed-sample demo offline-check fixtures schema verify-sources clean

install:
	cd backend && $(UV) venv .venv && $(UV) pip install -e ".[dev]"

dev:
	cd backend && .venv/bin/uvicorn grue.main:app --reload --port 8000

# Précharge le cache avec les VRAIES APIs (machine avec réseau requis).
preload:
	cd backend && .venv/bin/python scripts/preload.py

# Jeu d'amorçage SYNTHÉTIQUE étiqueté (dev hors ligne, fixtures) — voir DECISIONS.md.
seed-sample:
	cd backend && .venv/bin/python -c "from grue.seeds import seed_all; print(seed_all(), 'entrées synthétiques en cache')"

# Démo scénarisée : cache seul, tout miss échoue bruyamment.
demo:
	cd backend && DEMO_OFFLINE=1 .venv/bin/uvicorn grue.main:app --port 8000

test:
	cd backend && .venv/bin/python -m pytest tests/ -q

# Passe complète hors ligne (gate M8) : réseau coupé, parcours vitrine intégral.
offline-check:
	cd backend && DEMO_OFFLINE=1 GRUE_AGENT_FALLBACK=template .venv/bin/python scripts/offline_check.py

schema:
	cd backend && .venv/bin/python scripts/gen_schema.py

fixtures:
	cd backend && .venv/bin/python scripts/gen_fixtures.py

verify-sources:
	cd backend && .venv/bin/python scripts/verify_sources.py

clean:
	rm -rf backend/data backend/.pytest_cache
