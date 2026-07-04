"""Régénère contract/fixtures/ — obligation de fixtures (brief §7, M4+).

Toutes les fixtures sont produites PAR CE CODE (jamais éditées à la main) en
rejouant le vrai pipeline sur le jeu d'amorçage synthétique étiqueté :
- parcel_card.json, placement.json, photos.json, dossier_payload.json,
  dossier_payload_mismatch.json (défaut semé : CERFA 12 m² vs plan 15 m²),
  instructeur_verdict.json, chat_turns.json,
- session_lannion.json / session_epinal.json : deux sessions vitrines complètes.

Sans ANTHROPIC_API_KEY : notice/verdict en mode gabarit assumé
(notice_source="template", generated_by="precheck") et conversation Greffier
scriptée — signalés comme tels dans les fichiers.

Usage : .venv/bin/python scripts/gen_fixtures.py
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("GRUE_AGENT_FALLBACK", "template")
os.environ["GRUE_DB"] = str(Path(tempfile.mkdtemp(prefix="grue-fixtures-")) / "grue.db")
os.environ["DEMO_OFFLINE"] = "0"

FIXTURES = BACKEND / "contract" / "fixtures"

from PIL import Image  # noqa: E402

from grue.agents import greffier, instructeur  # noqa: E402
from grue.config import get_settings  # noqa: E402
from grue.dossier.assemble import assemble_dossier  # noqa: E402
from grue.photos import ingest_photo, set_annotation  # noqa: E402
from grue.placement import PlacementInput, compute_placement  # noqa: E402
from grue.resolve import resolve_address  # noqa: E402
from grue.seeds import SHOWCASE_ADDRESSES, seed_all  # noqa: E402
from grue.state import create_session, set_field  # noqa: E402


def _write(name: str, payload) -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    path = FIXTURES / name
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  {path.relative_to(BACKEND)}")


def _photo_bytes(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1024, 768), color).save(buf, format="JPEG")
    return buf.getvalue()


def _placement_for(entry: dict, width: float, length: float) -> PlacementInput:
    return PlacementInput(
        anchor_lat=entry["lat"],
        anchor_lon=entry["lon"],
        rotation_deg=-entry["parcel"]["bearing_deg"],
        width_m=width,
        length_m=length,
    )


def _scripted_chat(session_id: str) -> list[dict]:
    """Conversation Greffier scriptée (sans clé API) : le pipeline complet est
    exercé — extraction de chips, Change Contract, recalcul de complétude."""
    script = [
        {
            "reply_fr": "Bonjour ! Vous envisagez donc un abri de jardin. Quelle sera son "
            "emprise au sol en m², car elle détermine le seuil applicable (abri_dp_5_20) ?",
            "chip_updates": [{"field": "archetype", "value": "abri"}],
            "brief_complete": False,
        },
        {
            "reply_fr": "Merci : 12 m² placent votre abri dans la tranche « plus de 5 m² et "
            "jusqu'à 20 m² » (abri_dp_5_20) — une déclaration préalable suffit. "
            "Quels matériaux prévoyez-vous, pour la notice descriptive ?",
            "chip_updates": [{"field": "emprise_m2", "value": 12}],
            "brief_complete": True,
        },
        {
            "reply_fr": "Parfait, un bardage bois avec toiture en acier anthracite : je le "
            "note pour la notice. Votre brief est complet.",
            "chip_updates": [
                {"field": "materiaux_projet", "value": "bardage bois, toiture bac acier"},
                {"field": "couleur_projet", "value": "gris anthracite"},
            ],
            "brief_complete": True,
        },
    ]
    user_messages = [
        "Bonjour, je veux construire un abri de jardin derrière la maison.",
        "Il fera 12 m² au sol.",
        "Bardage bois et toiture en bac acier gris anthracite.",
    ]
    original = greffier.client.complete_structured
    responses = iter(script)

    def scripted(**kwargs):
        return next(responses)

    greffier.client.complete_structured = scripted
    turns = []
    try:
        for msg in user_messages:
            turn = greffier.chat_turn(session_id, msg)
            turns.append({"user_message": msg, "turn": turn.model_dump(mode="json")})
    finally:
        greffier.client.complete_structured = original
    return turns


def build_session(entry: dict, declared_emprise: float, drawn: tuple[float, float]) -> dict:
    session = create_session()
    card = resolve_address(session, entry["query"])
    set_field(session, "archetype", "abri", "user")
    set_field(session, "emprise_m2", declared_emprise, "user")
    set_field(session, "materiaux_projet", "bardage bois, toiture bac acier", "agent")
    set_field(session, "couleur_projet", "gris anthracite", "agent")
    placement = compute_placement(session, _placement_for(entry, *drawn))
    for role, color in (("dp6", (150, 160, 140)), ("dp7", (170, 150, 130)), ("dp8", (140, 150, 170))):
        meta = ingest_photo(session, f"{role}.jpg", _photo_bytes(color), role=role)
        if role == "dp6":
            set_annotation(session, meta.id, {"x": 0.55, "y": 0.6, "label_fr": "Abri projeté"})
    dossier = assemble_dossier(session)
    verdict = instructeur.review(dossier)
    return {
        "session_id": session,
        "card": card,
        "placement": placement,
        "dossier": dossier,
        "verdict": verdict,
    }


def main() -> None:
    print("génération des fixtures (jeu synthétique étiqueté, agents en mode gabarit) :")
    settings = get_settings()
    if settings.agents_enabled:
        print("  note : ANTHROPIC_API_KEY présent — notice/verdict générés par les agents réels")
    seed_all(with_tiles=True, tile_radius=2)

    lannion, epinal = SHOWCASE_ADDRESSES

    # Session propre (Lannion) : déclaré 12 m², dessiné 4×3 = 12 m².
    clean = build_session(lannion, declared_emprise=12.0, drawn=(4.0, 3.0))
    _write("parcel_card.json", clean["card"].model_dump(mode="json"))
    _write("placement.json", clean["placement"].model_dump(mode="json"))
    _write("photos.json", [p.model_dump(mode="json") for p in clean["dossier"].photos])
    _write("dossier_payload.json", clean["dossier"].model_dump(mode="json"))
    _write("instructeur_verdict.json", clean["verdict"].model_dump(mode="json"))

    # Défaut semé : le CERFA déclare 12 m², le plan dessine 5×3 = 15 m².
    mismatch = build_session(lannion, declared_emprise=12.0, drawn=(5.0, 3.0))
    assert mismatch["dossier"].coherence, "le défaut semé doit produire un écart de cohérence"
    _write("dossier_payload_mismatch.json", mismatch["dossier"].model_dump(mode="json"))

    # Conversation Greffier scriptée (pipeline réel, LLM scripté hors ligne).
    chat_session = create_session()
    resolve_address(chat_session, lannion["query"])
    turns = _scripted_chat(chat_session)
    _write(
        "chat_turns.json",
        {
            "note_fr": "Conversation générée par code via le pipeline Greffier réel ; "
            "réponses LLM scriptées (générateur : scripts/gen_fixtures.py).",
            "turns": turns,
        },
    )

    # Deux sessions vitrines complètes.
    epinal_session = build_session(epinal, declared_emprise=14.0, drawn=(4.0, 3.5))
    for name, data in (("session_lannion.json", clean), ("session_epinal.json", epinal_session)):
        _write(
            name,
            {
                "session_id": data["session_id"],
                "parcel_card": data["card"].model_dump(mode="json"),
                "placement": data["placement"].model_dump(mode="json"),
                "dossier_payload": data["dossier"].model_dump(mode="json"),
                "instructeur_verdict": data["verdict"].model_dump(mode="json"),
            },
        )
    print("fixtures régénérées.")


if __name__ == "__main__":
    main()
