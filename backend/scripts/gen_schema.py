"""Génère contract/schema.json — l'arbitre du contrat frontend/backend.

Usage : .venv/bin/python scripts/gen_schema.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from pydantic.json_schema import models_json_schema  # noqa: E402

from grue.contract import CONTRACT_MODELS  # noqa: E402


def main() -> None:
    _, top = models_json_schema(
        [(model, "serialization") for model in CONTRACT_MODELS],
        title="Grue — contrat frontend/backend (§7, gelé)",
        description=(
            "Généré depuis grue/contract.py via scripts/gen_schema.py. "
            "Noms de champs et enums doivent correspondre octet pour octet côté frontend. "
            "Ne pas éditer à la main."
        ),
    )
    out = BACKEND / "contract" / "schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(top, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"schéma écrit : {out} ({len(CONTRACT_MODELS)} modèles)")


if __name__ == "__main__":
    main()
