"""Placement du projet sur la parcelle (PUT /api/placement).

Entrée : rectangle en WGS84 (ancre centre + rotation + dimensions).
Sorties : distances perpendiculaires aux limites séparatives (Lambert-93),
notes de conformité issues du corpus (limites séparatives), polygone GeoJSON.
"""

from __future__ import annotations

import json

from pydantic import BaseModel, Field

from .contract import PlacementResult
from .db import get_conn
from .errors import NotFoundError, ValidationFailed
from .geo.crs import geojson_to_l93_geom, l93_geom_to_geojson
from .geo.geometry import (
    boundary_distances,
    placement_rectangle_l93,
    polygon_area_m2,
    project_inside_parcel,
)
from .resolve import load_parcel_card
from .rules.corpus import load_corpus
from .state import set_field

MIN_SEPARATION_M = 3.0  # règle nationale par défaut (corpus: prospect_limites_separatives)
ON_BOUNDARY_TOLERANCE_M = 0.10


class PlacementInput(BaseModel):
    anchor_lat: float = Field(ge=-90, le=90)
    anchor_lon: float = Field(ge=-180, le=180)
    rotation_deg: float = Field(default=0, ge=-360, le=360)
    width_m: float = Field(gt=0, le=200)
    length_m: float = Field(gt=0, le=200)


def compute_placement(session_id: str, placement: PlacementInput) -> PlacementResult:
    card = load_parcel_card(session_id)
    parcel = geojson_to_l93_geom(card.parcel_geojson)
    if parcel.geom_type == "MultiPolygon":
        parcel = max(parcel.geoms, key=lambda g: g.area)

    project = placement_rectangle_l93(
        placement.anchor_lon,
        placement.anchor_lat,
        placement.width_m,
        placement.length_m,
        placement.rotation_deg,
    )
    if not project_inside_parcel(project, parcel):
        raise ValidationFailed(
            "Le projet déborde de la parcelle.",
            "Déplacez ou réduisez le rectangle pour qu'il reste dans les limites cadastrales.",
        )

    edges = boundary_distances(project, parcel)
    distances = [e.distance_m for e in edges]
    min_distance = min(distances) if distances else 0.0
    corpus = load_corpus()
    prospect = corpus.by_id("prospect_limites_separatives")

    notes: list[str] = []
    if min_distance <= ON_BOUNDARY_TOLERANCE_M:
        notes.append(
            "Implantation en limite séparative : admise par la règle nationale par défaut, "
            "sous réserve du règlement de zone du PLU (prospect_limites_separatives)."
        )
    elif min_distance < MIN_SEPARATION_M:
        notes.append(
            f"Attention : {min_distance:.2f} m de la limite séparative, en dessous du retrait "
            f"minimal de {MIN_SEPARATION_M:.0f} m de la règle nationale par défaut "
            "(prospect_limites_separatives). Vérifiez le règlement de zone ; sinon, accolez le "
            "projet à la limite ou éloignez-le d'au moins 3 m."
        )
    else:
        notes.append(
            f"Retrait de {min_distance:.2f} m par rapport à la limite séparative la plus proche : "
            f"conforme au minimum de {MIN_SEPARATION_M:.0f} m de la règle nationale par défaut "
            "(prospect_limites_separatives)."
        )
    if prospect.confidence == "unverified":
        notes.append(
            "Le PLU local peut prévoir d'autres règles de prospect : à confirmer dans le "
            "règlement de zone (règle marquée « unverified » au corpus)."
        )

    emprise = polygon_area_m2(project)
    result = PlacementResult(
        session_id=session_id,
        polygon_geojson=l93_geom_to_geojson(project),
        emprise_m2=emprise,
        boundary_distances_m=[round(d, 2) for d in distances],
        min_boundary_distance_m=round(min_distance, 2),
        conformity_notes_fr=notes,
        rule_ids=[prospect.id],
    )

    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO placements (session_id, placement_json, result_json, updated_at)"
        " VALUES (?, ?, ?, datetime('now'))",
        (session_id, placement.model_dump_json(), result.model_dump_json()),
    )
    conn.commit()
    # L'emprise dessinée est une mesure géométrique calculée : provenance user
    # (c'est l'utilisateur qui a placé le rectangle).
    set_field(session_id, "largeur_m", placement.width_m, "user")
    set_field(session_id, "longueur_m", placement.length_m, "user")
    return result


def load_placement(session_id: str) -> tuple[PlacementInput, PlacementResult] | None:
    row = get_conn().execute(
        "SELECT placement_json, result_json FROM placements WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    if row is None:
        return None
    return (
        PlacementInput.model_validate(json.loads(row["placement_json"])),
        PlacementResult.model_validate(json.loads(row["result_json"])),
    )


def require_placement(session_id: str) -> tuple[PlacementInput, PlacementResult]:
    loaded = load_placement(session_id)
    if loaded is None:
        raise NotFoundError(
            "Aucun placement de projet pour cette session.",
            "Placez d'abord le projet sur la parcelle (PUT /api/placement).",
        )
    return loaded
