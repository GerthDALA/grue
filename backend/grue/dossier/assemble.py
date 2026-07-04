"""Assemblage du dossier (GET /api/dossier) → DossierPayload.

Règle §2.3 : toutes les surfaces du payload sortent d'un calcul Python —
soit la géométrie du placement (valeurs « dessinées »), soit les valeurs
déclarées validées de l'état projet. Les nombres du Rédacteur sont ignorés.

Le backend pré-calcule aussi les écarts de cohérence (CERFA ↔ plan) que
l'Instructeur Simulé recevra : l'agent confirme et articule, il ne calcule pas.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..agents import redacteur
from ..contract import (
    CerfaField,
    Chip,
    CoherenceDiff,
    ComputedValues,
    DossierPayload,
    ParcelCard,
    PlanPiece,
)
from ..photos import ROLE_TITLES_FR, list_photos
from ..placement import load_placement
from ..plans.dp1 import build_dp1_svg
from ..plans.dp2 import build_dp2_svg
from ..resolve import brief_from_state, determination_for, load_parcel_card
from ..state import get_fields

COHERENCE_TOLERANCE_M2 = 0.5

PIECE_TITLES_FR = {
    "DP1": "Plan de situation du terrain",
    "DP2": "Plan de masse des constructions",
    "DP3": "Plan en coupe du terrain et de la construction",
    "DP4": "Plan des façades et des toitures",
    "DP5": "Représentation de l'aspect extérieur",
    "DP6": "Document graphique d'insertion",
    "DP7": "Photographie de l'environnement proche",
    "DP8": "Photographie de l'environnement lointain",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def compute_values(session_id: str) -> ComputedValues:
    """Valeurs numériques du dossier — géométrie et état validé, uniquement."""
    fields = get_fields(session_id)

    def declared(name: str) -> float | None:
        raw = fields.get(name, {}).get("value")
        try:
            return round(float(raw), 2) if raw is not None else None
        except (TypeError, ValueError):
            return None

    loaded = load_placement(session_id)
    emprise_drawn = loaded[1].emprise_m2 if loaded else None
    distances = loaded[1].boundary_distances_m if loaded else []
    min_distance = loaded[1].min_boundary_distance_m if loaded else None

    archetype = fields.get("archetype", {}).get("value")
    creee = declared("surface_creee_m2")
    if creee is None and archetype in {"abri", "extension"}:
        creee = declared("emprise_m2")
    existante = declared("surface_existante_m2")
    totale = (
        round((existante or 0.0) + creee, 2)
        if archetype == "extension" and creee is not None
        else None
    )
    return ComputedValues(
        emprise_projet_m2=emprise_drawn if emprise_drawn is not None else declared("emprise_m2"),
        surface_plancher_creee_m2=creee,
        surface_existante_m2=existante,
        surface_totale_apres_m2=totale,
        boundary_distances_m=distances,
        min_boundary_distance_m=min_distance,
    )


def build_cerfa(
    card: ParcelCard,
    fields: dict,
    computed: ComputedValues,
    description_travaux_fr: str,
    materiaux_fr: str,
) -> list[CerfaField]:
    """Mapping CERFA 13703*12 — déterministe. `computed=True` = valeur calculée Python."""

    def declared(name: str):
        return fields.get(name, {}).get("value")

    archetype = declared("archetype")
    rows = [
        CerfaField(cerfa_ref="1", label_fr="Identité du déclarant", value="Déclarant (démo Grue — sans compte)"),
        CerfaField(cerfa_ref="3.1", label_fr="Adresse du terrain", value=card.address_label),
        CerfaField(cerfa_ref="3.2", label_fr="Références cadastrales", value=f"Section {card.section}, parcelle {card.numero} ({card.parcel_id})"),
        CerfaField(cerfa_ref="3.3", label_fr="Superficie du terrain (m²)", value=card.contenance_m2, computed=True),
        CerfaField(cerfa_ref="4.1", label_fr="Nature des travaux — courte description", value=description_travaux_fr),
        CerfaField(cerfa_ref="4.2", label_fr="Matériaux et couleurs", value=materiaux_fr),
    ]
    if declared("emprise_m2") is not None:
        rows.append(
            CerfaField(cerfa_ref="5.1", label_fr="Emprise au sol créée (m², déclarée)", value=float(declared("emprise_m2")), computed=True)
        )
    if computed.surface_plancher_creee_m2 is not None:
        rows.append(
            CerfaField(cerfa_ref="5.2", label_fr="Surface de plancher créée (m²)", value=computed.surface_plancher_creee_m2, computed=True)
        )
    if archetype == "extension":
        if computed.surface_existante_m2 is not None:
            rows.append(
                CerfaField(cerfa_ref="5.3", label_fr="Surface de plancher existante (m²)", value=computed.surface_existante_m2, computed=True)
            )
        if computed.surface_totale_apres_m2 is not None:
            rows.append(
                CerfaField(cerfa_ref="5.4", label_fr="Surface de plancher totale après travaux (m²)", value=computed.surface_totale_apres_m2, computed=True)
            )
    if archetype == "piscine" and declared("bassin_m2") is not None:
        rows.append(
            CerfaField(cerfa_ref="5.5", label_fr="Superficie du bassin (m²)", value=float(declared("bassin_m2")), computed=True)
        )
    if declared("hauteur_m") is not None:
        rows.append(
            CerfaField(cerfa_ref="5.6", label_fr="Hauteur de la construction (m)", value=float(declared("hauteur_m")), computed=True)
        )
    return rows


def compute_coherence(fields: dict, computed: ComputedValues) -> list[CoherenceDiff]:
    """Écarts déclaré (CERFA) ↔ dessiné (plan DP2), pré-calculés pour l'Instructeur."""
    diffs: list[CoherenceDiff] = []
    declared = fields.get("emprise_m2", {}).get("value")
    loaded_drawn = computed.emprise_projet_m2
    if declared is not None and loaded_drawn is not None:
        try:
            declared_f = float(declared)
        except (TypeError, ValueError):
            return diffs
        delta = round(abs(declared_f - loaded_drawn), 2)
        if declared_f != loaded_drawn and delta > COHERENCE_TOLERANCE_M2:
            diffs.append(
                CoherenceDiff(
                    field="emprise_m2",
                    cerfa_value=declared_f,
                    plan_value=loaded_drawn,
                    delta=delta,
                    message_fr=(
                        f"Incohérence : le CERFA déclare {declared_f:g} m² d'emprise, mais le plan de masse "
                        f"(DP2) mesure {loaded_drawn:g} m² (écart de {delta:g} m²). Alignez la déclaration et le plan."
                    ),
                )
            )
    return diffs


def build_pieces(session_id: str, card: ParcelCard) -> list[PlanPiece]:
    pieces: list[PlanPiece] = []
    now = _now_iso()

    loaded = load_placement(session_id)
    pieces.append(
        PlanPiece(code="DP1", title_fr=PIECE_TITLES_FR["DP1"], status="pret", svg=build_dp1_svg(card), generated_at=now)
    )
    if loaded:
        pieces.append(
            PlanPiece(
                code="DP2",
                title_fr=PIECE_TITLES_FR["DP2"],
                status="pret",
                svg=build_dp2_svg(card, loaded[0], loaded[1]),
                generated_at=now,
            )
        )
    else:
        pieces.append(PlanPiece(code="DP2", title_fr=PIECE_TITLES_FR["DP2"], status="manquant"))
    # Hors périmètre V1 (brief §9) : jamais de dessin coté depuis des photos.
    for code in ("DP3", "DP4", "DP5"):
        pieces.append(PlanPiece(code=code, title_fr=PIECE_TITLES_FR[code], status="bientot"))

    photos = list_photos(session_id)
    roles_present = {p.role for p in photos}
    for code in ("DP6", "DP7", "DP8"):
        status = "pret" if code.lower() in roles_present else "manquant"
        pieces.append(PlanPiece(code=code, title_fr=PIECE_TITLES_FR[code], status=status))
    return pieces


def assemble_dossier(session_id: str) -> DossierPayload:
    card = load_parcel_card(session_id)
    fields = get_fields(session_id)
    archetype = fields.get("archetype", {}).get("value")
    computed = compute_values(session_id)

    notice = redacteur.draft_notice(fields, card.address_label, archetype)
    cerfa = build_cerfa(
        card,
        fields,
        computed,
        notice["description_travaux_fr"] or "Travaux soumis à déclaration préalable.",
        notice["materiaux_couleurs_fr"] or "Non renseigné.",
    )
    determination = determination_for(session_id, card)
    brief = brief_from_state(session_id)
    _ = brief  # la détermination ci-dessus utilise déjà le brief validé

    return DossierPayload(
        session_id=session_id,
        generated_at=_now_iso(),
        parcel=card,
        brief={name: data["value"] for name, data in fields.items()},
        field_sources={name: data["source"] for name, data in fields.items()},
        archetype=archetype,
        determination=determination,
        cerfa=cerfa,
        notice_fr=notice["notice_fr"],
        notice_source=notice["notice_source"],
        pieces=build_pieces(session_id, card),
        photos=list_photos(session_id),
        computed=computed,
        coherence=compute_coherence(fields, computed),
    )
