"""État projet par session + Change Contract (règle §2.4 du brief).

- Chaque champ porte sa provenance (`user | agent | vision | ban | apicarto | gpu`).
- Un champ posé par l'utilisateur n'est JAMAIS écrasé par un agent : la tentative
  devient une « suggestion », renvoyée séparément au frontend.
- La vision ne mesure jamais : toute écriture d'un champ dimensionnel avec
  source="vision" est rejetée au niveau de la couche d'état (et du schéma agent).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from .contract import Chip, Source
from .db import get_conn
from .errors import NotFoundError, ValidationFailed

# Champs dimensionnels : interdits en écriture depuis la vision (photos).
DIMENSION_FIELDS = {
    "emprise_m2",
    "bassin_m2",
    "surface_creee_m2",
    "surface_existante_m2",
    "largeur_m",
    "longueur_m",
    "hauteur_m",
    "couverture_hauteur_m",
}

FIELD_LABELS_FR: dict[str, str] = {
    "archetype": "Type de projet",
    "emprise_m2": "Emprise au sol",
    "bassin_m2": "Surface du bassin",
    "surface_creee_m2": "Surface créée",
    "surface_existante_m2": "Surface existante",
    "largeur_m": "Largeur",
    "longueur_m": "Longueur",
    "hauteur_m": "Hauteur",
    "couverture_hauteur_m": "Hauteur de couverture",
    "couverture_haute": "Couverture ≥ 1,80 m",
    "near_monument_500m": "À moins de 500 m d'un monument",
    "materiaux_existants": "Matériaux existants",
    "materiaux_projet": "Matériaux du projet",
    "couleur_projet": "Couleur du projet",
    "usage_projet": "Usage prévu",
    "description_projet": "Description du projet",
}

FIELD_UNITS: dict[str, str] = {
    "emprise_m2": "m²",
    "bassin_m2": "m²",
    "surface_creee_m2": "m²",
    "surface_existante_m2": "m²",
    "largeur_m": "m",
    "longueur_m": "m",
    "hauteur_m": "m",
    "couverture_hauteur_m": "m",
}

VALID_SOURCES: set[str] = {"user", "agent", "vision", "ban", "apicarto", "gpu"}


@dataclass
class FieldWrite:
    field: str
    accepted: bool
    chip: Chip


def create_session() -> str:
    session_id = uuid.uuid4().hex[:12]
    conn = get_conn()
    conn.execute("INSERT INTO sessions (id) VALUES (?)", (session_id,))
    conn.commit()
    return session_id


def require_session(session_id: str) -> None:
    row = get_conn().execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        raise NotFoundError(
            "Session inconnue ou expirée.",
            "Créez une nouvelle session via POST /api/session.",
        )


def _chip(field: str, value, source: Source) -> Chip:
    return Chip(
        field=field,
        label_fr=FIELD_LABELS_FR.get(field, field),
        value=value,
        unit=FIELD_UNITS.get(field),
        source=source,
        editable=field != "archetype",
    )


def set_field(session_id: str, field: str, value, source: Source) -> FieldWrite:
    """Écrit un champ en respectant le Change Contract.

    Retourne accepted=False (et une suggestion persistée) quand un agent tente
    d'écraser une valeur posée par l'utilisateur.
    """
    if source not in VALID_SOURCES:
        raise ValidationFailed(f"Source de champ invalide : {source}.", "Sources admises : user, agent, vision, ban, apicarto, gpu.")
    if source == "vision" and field in DIMENSION_FIELDS:
        raise ValidationFailed(
            f"La vision ne mesure jamais : le champ dimensionnel « {field} » ne peut pas provenir d'une photo.",
            "Demandez la dimension à l'utilisateur.",
        )
    conn = get_conn()
    row = conn.execute(
        "SELECT source FROM state_fields WHERE session_id = ? AND field = ?",
        (session_id, field),
    ).fetchone()
    if row is not None and row["source"] == "user" and source != "user":
        conn.execute(
            "INSERT INTO suggestions (session_id, field, value_json, source) VALUES (?, ?, ?, ?)",
            (session_id, field, json.dumps(value, ensure_ascii=False), source),
        )
        conn.commit()
        return FieldWrite(field=field, accepted=False, chip=_chip(field, value, source))
    conn.execute(
        "INSERT INTO state_fields (session_id, field, value_json, source, updated_at)"
        " VALUES (?, ?, ?, ?, datetime('now'))"
        " ON CONFLICT(session_id, field) DO UPDATE SET"
        " value_json = excluded.value_json, source = excluded.source, updated_at = excluded.updated_at",
        (session_id, field, json.dumps(value, ensure_ascii=False), source),
    )
    conn.commit()
    return FieldWrite(field=field, accepted=True, chip=_chip(field, value, source))


def get_fields(session_id: str) -> dict[str, dict]:
    rows = get_conn().execute(
        "SELECT field, value_json, source FROM state_fields WHERE session_id = ?",
        (session_id,),
    ).fetchall()
    return {
        r["field"]: {"value": json.loads(r["value_json"]), "source": r["source"]} for r in rows
    }


def get_field(session_id: str, field: str):
    return get_fields(session_id).get(field)


def get_suggestions(session_id: str) -> list[Chip]:
    rows = get_conn().execute(
        "SELECT field, value_json, source FROM suggestions WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    return [_chip(r["field"], json.loads(r["value_json"]), r["source"]) for r in rows]


def chips_for(session_id: str) -> list[Chip]:
    return [
        _chip(field, data["value"], data["source"])
        for field, data in sorted(get_fields(session_id).items())
    ]
