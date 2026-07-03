"""M1 — pipeline de résolution : BAN → parcelle → zone, Lambert-93, cache chaud."""

from __future__ import annotations

import time

import pytest

from grue.errors import CacheMissOffline, NotFoundError
from grue.geo.crs import geojson_to_l93_geom
from grue.resolve import load_parcel_card, resolve_address
from grue.seeds import SHOWCASE_ADDRESSES
from grue.state import create_session


@pytest.mark.usefixtures("seeded", "offline")
def test_both_showcase_addresses_resolve_offline():
    for entry in SHOWCASE_ADDRESSES:
        session = create_session()
        card = resolve_address(session, entry["query"])
        assert card.citycode == entry["citycode"]
        assert card.parcel_id == f"{entry['citycode']}000{entry['parcel']['section']}{entry['parcel']['numero']}"
        assert card.section == entry["parcel"]["section"]
        assert card.zone_code == entry["zone"]["libelle"]
        assert card.zone_type == "U"
        assert card.is_plu is True
        assert card.protected_area is False
        # Le jeu d'amorçage est synthétique et doit être signalé comme tel.
        assert card.synthetic is True
        # Provenances posées par le pipeline.
        assert card.field_sources["parcel_id"] == "apicarto"
        assert card.field_sources["zone_code"] == "gpu"
        # La carte est mémorisée pour la session.
        assert load_parcel_card(session).parcel_id == card.parcel_id


@pytest.mark.usefixtures("seeded", "offline")
def test_warm_cache_resolution_under_500ms():
    session = create_session()
    query = SHOWCASE_ADDRESSES[0]["query"]
    resolve_address(session, query)  # premier passage (déjà en cache de toute façon)
    t0 = time.perf_counter()
    resolve_address(session, query)
    assert (time.perf_counter() - t0) < 0.5


@pytest.mark.usefixtures("seeded", "offline")
def test_parcel_geometry_area_consistent_in_l93():
    session = create_session()
    entry = SHOWCASE_ADDRESSES[0]
    card = resolve_address(session, entry["query"])
    geom = geojson_to_l93_geom(card.parcel_geojson)
    expected = entry["parcel"]["width"] * entry["parcel"]["depth"]
    assert abs(geom.area - expected) / expected < 0.01  # aire métrique cohérente


@pytest.mark.usefixtures("seeded", "offline")
def test_unknown_address_fails_loudly_offline():
    session = create_session()
    with pytest.raises((CacheMissOffline, NotFoundError)):
        resolve_address(session, "1 rue qui n'existe pas 00000 Nulle-Part")
