"""M4/M5 — placement (distances vérifiées à la main) + DP2/DP1 SVG."""

from __future__ import annotations

import re

import pytest

from grue.placement import PlacementInput, compute_placement, require_placement
from grue.plans import svgkit as k
from grue.plans.dp1 import build_dp1_svg
from grue.plans.dp2 import build_dp2_svg
from grue.resolve import load_parcel_card, resolve_address
from grue.seeds import SHOWCASE_ADDRESSES
from grue.state import create_session

LANNION = SHOWCASE_ADDRESSES[0]


@pytest.fixture
def lannion_session(seeded, offline):
    s = create_session()
    resolve_address(s, LANNION["query"])
    return s


def centered_placement() -> PlacementInput:
    # Rectangle 4 × 3 m au centre exact de la parcelle synthétique de Lannion
    # (21,5 × 30 m, orientée +12°). rotation_deg est horaire ; l'orientation
    # +12° trigonométrique de la parcelle correspond donc à -12°.
    return PlacementInput(
        anchor_lat=LANNION["lat"],
        anchor_lon=LANNION["lon"],
        rotation_deg=-LANNION["parcel"]["bearing_deg"],
        width_m=4.0,
        length_m=3.0,
    )


def test_distances_match_hand_computed_values(lannion_session):
    """Gate M4 : parcelle 21,5 × 30 m, projet 4 × 3 m centré, même orientation.
    Distances attendues : (21,5−4)/2 = 8,75 m et (30−3)/2 = 13,5 m, à ±0,05 m."""
    result = compute_placement(lannion_session, centered_placement())
    assert result.emprise_m2 == pytest.approx(12.0, abs=0.01)
    distances = sorted(result.boundary_distances_m)
    assert distances[0] == pytest.approx(8.75, abs=0.05)
    assert distances[1] == pytest.approx(8.75, abs=0.05)
    assert distances[2] == pytest.approx(13.5, abs=0.05)
    assert distances[3] == pytest.approx(13.5, abs=0.05)
    assert result.min_boundary_distance_m == pytest.approx(8.75, abs=0.05)
    # 8,75 m ≥ 3 m : conforme à la règle nationale par défaut.
    assert any("conforme" in n for n in result.conformity_notes_fr)
    assert result.rule_ids == ["prospect_limites_separatives"]


def test_close_placement_flags_separation_rule(lannion_session):
    # Décalé pour approcher une limite à ~1 m : note d'alerte (retrait < 3 m).
    from grue.geo.crs import l93_to_lonlat, lonlat_to_l93

    cx, cy = lonlat_to_l93(LANNION["lon"], LANNION["lat"])
    import math

    theta = math.radians(LANNION["parcel"]["bearing_deg"])
    # Translation de +7,75 m le long de l'axe « largeur » de la parcelle :
    # distance à la limite = 21,5/2 − 7,75 − 4/2 = 1,0 m.
    dx, dy = 7.75 * math.cos(theta), 7.75 * math.sin(theta)
    lon, lat = l93_to_lonlat(cx + dx, cy + dy)
    placement = centered_placement().model_copy(update={"anchor_lon": lon, "anchor_lat": lat})
    result = compute_placement(lannion_session, placement)
    assert result.min_boundary_distance_m == pytest.approx(1.0, abs=0.05)
    assert any("Attention" in n for n in result.conformity_notes_fr)


def test_placement_outside_parcel_rejected(lannion_session):
    from grue.errors import ValidationFailed

    too_big = centered_placement().model_copy(update={"width_m": 50.0, "length_m": 50.0})
    with pytest.raises(ValidationFailed):
        compute_placement(lannion_session, too_big)


def test_placement_persists(lannion_session):
    compute_placement(lannion_session, centered_placement())
    placement, result = require_placement(lannion_session)
    assert placement.width_m == 4.0
    assert result.emprise_m2 == pytest.approx(12.0, abs=0.01)


# --- DP2 --------------------------------------------------------------------

def test_dp2_svg_measures_true_at_stated_scale(lannion_session):
    result = compute_placement(lannion_session, centered_placement())
    card = load_parcel_card(lannion_session)
    placement, _ = require_placement(lannion_session)
    svg = build_dp2_svg(card, placement, result)

    match = re.search(r"Échelle 1:(\d+)", svg)
    assert match, "échelle absente du plan"
    scale = int(match.group(1))
    assert scale in k.SCALES

    # Le SVG mesure juste : X m → X × 1000/échelle mm (vérifié sur le projecteur).
    from grue.plans.dp2 import _Projector

    proj = _Projector((0.0, 0.0, 40.0, 40.0), scale)
    (x1, y1), (x2, y2) = proj.pt(0, 0), proj.pt(10, 0)
    assert abs((x2 - x1) - 10 * 1000.0 / scale) < 1e-6
    assert y1 == y2

    # Cotations : dimensions du projet et distances aux limites recalculées.
    assert "4 m" in svg and "3 m" in svg
    assert "8.75 m" in svg
    # Habillage obligatoire : nord, échelle graphique, hachures, cartouche.
    assert ">N</text>" in svg
    assert "url(#hachures)" in svg
    assert "DP2" in svg and "Plan de masse" in svg
    assert card.address_label in svg
    # Données synthétiques signalées sur le document lui-même.
    assert "DÉMONSTRATION" in svg


# --- DP1 --------------------------------------------------------------------

def test_dp1_renders_for_both_showcase_addresses(seeded, offline):
    for entry in SHOWCASE_ADDRESSES:
        s = create_session()
        card = resolve_address(s, entry["query"])
        svg = build_dp1_svg(card)
        assert svg.count("data:image/png;base64,") == 18  # 2 cadres × 9 tuiles
        assert "Extrait large" in svg and "Extrait rapproché" in svg
        assert "DP1" in svg and card.address_label in svg
        assert "≈ 1:" in svg
        assert "TUILES SYNTHÉTIQUES" in svg.upper()


def test_dp1_fails_loudly_on_missing_tiles(offline, isolated_db):
    # Cache vide : la génération DP1 doit échouer bruyamment, jamais inventer un fond.
    from grue.errors import CacheMissOffline
    from grue.seeds import SHOWCASE_ADDRESSES, seed_all

    seed_all(with_tiles=False)
    s = create_session()
    card = resolve_address(s, SHOWCASE_ADDRESSES[0]["query"])
    with pytest.raises(CacheMissOffline):
        build_dp1_svg(card)
