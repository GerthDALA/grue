"""Pipeline de résolution : adresse → parcelle légale → zone PLU → détermination.

Un seul appel (GET /api/resolve) enchaîne BAN → API Carto cadastre → API Carto GPU,
mémorise la ParcelCard pour la session, et calcule la détermination si le brief
contient déjà assez de métriques.
"""

from __future__ import annotations

import json

from .contract import Determination, ParcelCard
from .db import get_conn
from .errors import NotFoundError
from .geo import apicarto, ban
from .rules.engine import RulesBrief, RulesZoning, determine
from .state import get_fields


def zoning_from_card(card: ParcelCard) -> RulesZoning:
    return RulesZoning(
        zone_type=card.zone_type,
        zone_code=card.zone_code,
        is_plu=card.is_plu,
        protected=card.protected_area,
    )


def brief_from_state(session_id: str) -> RulesBrief | None:
    fields = get_fields(session_id)
    archetype = fields.get("archetype", {}).get("value")
    if not archetype:
        return None

    def num(name: str) -> float | None:
        raw = fields.get(name, {}).get("value")
        try:
            return float(raw) if raw is not None else None
        except (TypeError, ValueError):
            return None

    def flag(name: str) -> bool:
        return bool(fields.get(name, {}).get("value"))

    emprise = num("emprise_m2")
    if emprise is None and num("largeur_m") and num("longueur_m"):
        emprise = round(num("largeur_m") * num("longueur_m"), 2)
    couverture_haute = flag("couverture_haute") or (
        (num("couverture_hauteur_m") or 0) >= 1.80
    )
    return RulesBrief(
        archetype=archetype,
        emprise_m2=emprise,
        bassin_m2=num("bassin_m2"),
        couverture_haute=couverture_haute,
        surface_creee_m2=num("surface_creee_m2"),
        surface_existante_m2=num("surface_existante_m2"),
        near_monument_500m=flag("near_monument_500m"),
    )


def determination_for(session_id: str, card: ParcelCard) -> Determination | None:
    brief = brief_from_state(session_id)
    if brief is None:
        return None
    return determine(brief, zoning_from_card(card))


def resolve_address(session_id: str, address: str) -> ParcelCard:
    geo = ban.geocode(address)
    parcel = apicarto.fetch_parcel(geo.lon, geo.lat)
    zone = apicarto.fetch_zone(geo.lon, geo.lat)

    card = ParcelCard(
        session_id=session_id,
        address_label=geo.label,
        citycode=geo.citycode,
        commune=geo.city,
        postcode=geo.postcode,
        lat=geo.lat,
        lon=geo.lon,
        parcel_id=parcel.parcel_id,
        section=parcel.section,
        numero=parcel.numero,
        contenance_m2=parcel.contenance_m2,
        parcel_geojson=parcel.geometry_geojson,
        zone_code=zone.zone_code,
        zone_type=zone.zone_type,  # type: ignore[arg-type]
        zone_libelle=zone.libelle,
        partition=zone.partition,
        is_plu=zone.is_plu,
        protected_area=zone.protected,
        determination=None,
        synthetic=geo.synthetic or parcel.synthetic or zone.synthetic,
        field_sources={
            "address_label": "ban",
            "citycode": "ban",
            "lat": "ban",
            "lon": "ban",
            "parcel_id": "apicarto",
            "section": "apicarto",
            "numero": "apicarto",
            "contenance_m2": "apicarto",
            "parcel_geojson": "apicarto",
            "zone_code": "gpu",
            "zone_type": "gpu",
            "zone_libelle": "gpu",
            "partition": "gpu",
        },
    )
    card.determination = determination_for(session_id, card)
    save_parcel_card(card)
    return card


def save_parcel_card(card: ParcelCard) -> None:
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO parcels (session_id, card_json, updated_at)"
        " VALUES (?, ?, datetime('now'))",
        (card.session_id, card.model_dump_json()),
    )
    conn.commit()


def load_parcel_card(session_id: str) -> ParcelCard:
    row = get_conn().execute(
        "SELECT card_json FROM parcels WHERE session_id = ?", (session_id,)
    ).fetchone()
    if row is None:
        raise NotFoundError(
            "Aucune parcelle résolue pour cette session.",
            "Appelez d'abord GET /api/resolve?address=…&session=….",
        )
    return ParcelCard.model_validate(json.loads(row["card_json"]))
