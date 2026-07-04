"""Greffier — agent d'élicitation conversationnelle (POST /api/chat).

Français chaleureux et précis, UNE question par tour, chaque question brièvement
justifiée. Reçoit l'extrait de corpus de l'archétype émergent pour poser des
questions juridiquement pertinentes. Chaque extraction revient en `chip_updates`
structurés ; la couche d'état applique le Change Contract (les champs `user`
ne sont jamais écrasés — les tentatives deviennent des suggestions).
"""

from __future__ import annotations

from ..contract import ChatTurn, Chip
from ..db import get_conn
from ..resolve import brief_from_state, load_parcel_card, zoning_from_card
from ..rules.corpus import load_corpus
from ..rules.engine import missing_metrics
from ..state import (
    DIMENSION_FIELDS,
    FIELD_LABELS_FR,
    FIELD_UNITS,
    get_fields,
    get_suggestions,
    set_field,
)
from . import client

ARCHETYPES = ["abri", "piscine", "extension", "cloture", "facade"]

# Champs que le Greffier a le droit d'émettre (enum du schéma structuré).
GREFFIER_FIELDS = sorted(FIELD_LABELS_FR.keys())

_SCHEMA = {
    "type": "object",
    "properties": {
        "reply_fr": {"type": "string"},
        "chip_updates": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "field": {"type": "string", "enum": GREFFIER_FIELDS},
                    "value": {
                        "anyOf": [
                            {"type": "string"},
                            {"type": "number"},
                            {"type": "boolean"},
                        ]
                    },
                },
                "required": ["field", "value"],
                "additionalProperties": False,
            },
        },
        "brief_complete": {"type": "boolean"},
    },
    "required": ["reply_fr", "chip_updates", "brief_complete"],
    "additionalProperties": False,
}

_SYSTEM_TEMPLATE = """Tu es le Greffier de Grue, copilote français de déclaration préalable de travaux.

Ton rôle : compléter le dossier du particulier par la conversation, en français
chaleureux et précis (vouvoiement).

Règles impératives :
- UNE seule question par tour, jamais deux.
- Justifie brièvement chaque question (ex. « …car elle détermine le seuil applicable »).
- Tu ne cites JAMAIS la loi de mémoire : appuie-toi uniquement sur l'extrait de
  corpus ci-dessous et cite les ids entre parenthèses quand tu expliques un seuil.
- Toute information factuelle donnée par l'utilisateur est restituée dans
  `chip_updates` (champ + valeur). N'invente jamais de valeur.
- Les dimensions viennent de l'utilisateur, jamais d'une estimation de ta part.
- `brief_complete` = true uniquement quand toutes les métriques nécessaires à la
  détermination sont connues.

Extrait du corpus de règles (seule source juridique autorisée) :
{corpus_extract}

État actuel du projet (champ = valeur [provenance]) :
{state_summary}

Métriques encore manquantes pour trancher : {missing}

Champs autorisés dans chip_updates : {fields}.
Unités attendues : surfaces en m², longueurs en m (nombres décimaux, point ou virgule acceptés à l'oral mais la valeur émise est un nombre JSON).
"""


def _state_summary(session_id: str) -> str:
    fields = get_fields(session_id)
    if not fields:
        return "(vide)"
    return "\n".join(
        f"- {name} = {data['value']!r} [{data['source']}]" for name, data in sorted(fields.items())
    )


def _chat_history(session_id: str) -> list[dict]:
    rows = get_conn().execute(
        "SELECT role, content FROM chat_log WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def _log(session_id: str, role: str, content: str) -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO chat_log (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, role, content),
    )
    conn.commit()


def _coerce_value(field: str, value):
    """Sortie LLM = entrée non fiable : coercition/validation en Python."""
    if field in DIMENSION_FIELDS:
        if isinstance(value, bool):
            raise ValueError(f"{field} attend un nombre")
        if isinstance(value, str):
            value = value.replace(",", ".").replace("m²", "").replace("m2", "").strip()
        value = float(value)
        if not (0 < value < 100000):
            raise ValueError(f"{field} hors de la plage plausible : {value}")
        return round(value, 2)
    if field == "archetype":
        if value not in ARCHETYPES:
            raise ValueError(f"archétype inconnu : {value}")
        return value
    if field in {"couverture_haute", "near_monument_500m"}:
        return bool(value)
    return value


def _current_missing(session_id: str) -> list[str]:
    brief = brief_from_state(session_id)
    if brief is None:
        return ["archetype"]
    return missing_metrics(brief)


def chat_turn(session_id: str, user_message: str) -> ChatTurn:
    """Un tour de Greffier : LLM → chips validés → Change Contract → réponse."""
    fields = get_fields(session_id)
    archetype = fields.get("archetype", {}).get("value")
    corpus_extract = load_corpus().extract_for(archetype)
    missing = _current_missing(session_id)

    system = _SYSTEM_TEMPLATE.format(
        corpus_extract=corpus_extract,
        state_summary=_state_summary(session_id),
        missing=", ".join(missing) if missing else "(aucune)",
        fields=", ".join(GREFFIER_FIELDS),
    )
    messages = _chat_history(session_id) + [{"role": "user", "content": user_message}]

    raw = client.complete_structured(system=system, messages=messages, schema=_SCHEMA)

    accepted: list[Chip] = []
    for update in raw.get("chip_updates", []):
        field = update.get("field")
        if field not in FIELD_LABELS_FR:
            continue  # champ hors contrat : ignoré
        try:
            value = _coerce_value(field, update.get("value"))
        except (ValueError, TypeError):
            continue  # valeur invalide du LLM : ignorée, jamais stockée
        write = set_field(session_id, field, value, "agent")
        if write.accepted:
            accepted.append(write.chip)

    _log(session_id, "user", user_message)
    reply_fr = str(raw.get("reply_fr", "")).strip() or "Pouvez-vous préciser votre projet ?"
    _log(session_id, "assistant", reply_fr)

    # brief_complete : décision recalculée côté Python, pas seulement déclarée par le LLM.
    still_missing = _current_missing(session_id)
    brief_complete = bool(raw.get("brief_complete")) and not still_missing

    # Recalcule la détermination si une parcelle est résolue.
    from ..errors import NotFoundError
    from ..resolve import determination_for, save_parcel_card

    try:
        card = load_parcel_card(session_id)
    except NotFoundError:
        card = None  # pas encore de parcelle : la détermination viendra après /api/resolve
    if card is not None:
        card.determination = determination_for(session_id, card)
        save_parcel_card(card)

    return ChatTurn(
        session_id=session_id,
        reply_fr=reply_fr,
        chip_updates=accepted,
        suggestions=get_suggestions(session_id),
        brief_complete=brief_complete,
    )
