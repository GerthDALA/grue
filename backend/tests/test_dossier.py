"""M6 — assemblage du dossier : surfaces traçables, CERFA déterministe, cohérence."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from grue.dossier.assemble import assemble_dossier, compute_coherence, compute_values
from grue.photos import ingest_photo
from grue.placement import PlacementInput, compute_placement
from grue.resolve import resolve_address
from grue.seeds import SHOWCASE_ADDRESSES
from grue.state import create_session, get_fields, set_field

LANNION = SHOWCASE_ADDRESSES[0]


def jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (900, 700), (160, 150, 140)).save(buf, format="JPEG")
    return buf.getvalue()


def make_session(monkeypatch, declared=12.0, drawn=(4.0, 3.0), with_photos=True) -> str:
    monkeypatch.setenv("GRUE_AGENT_FALLBACK", "template")
    s = create_session()
    resolve_address(s, LANNION["query"])
    set_field(s, "archetype", "abri", "user")
    set_field(s, "emprise_m2", declared, "user")
    compute_placement(
        s,
        PlacementInput(
            anchor_lat=LANNION["lat"],
            anchor_lon=LANNION["lon"],
            rotation_deg=-LANNION["parcel"]["bearing_deg"],
            width_m=drawn[0],
            length_m=drawn[1],
        ),
    )
    if with_photos:
        for role in ("dp6", "dp7", "dp8"):
            ingest_photo(s, f"{role}.jpg", jpeg(), role=role)
    return s


@pytest.mark.usefixtures("seeded", "offline")
def test_dossier_payload_complete_and_consistent(monkeypatch):
    s = make_session(monkeypatch)
    d = assemble_dossier(s)
    assert d.session_id == s
    assert d.archetype == "abri"
    assert d.determination.verdict == "DP"
    # Surfaces : traçables à un calcul Python (géométrie du placement 4×3 m).
    assert d.computed.emprise_projet_m2 == pytest.approx(12.0, abs=0.01)
    assert d.computed.min_boundary_distance_m == pytest.approx(8.75, abs=0.05)
    # CERFA déterministe : emprise déclarée présente et marquée computed.
    cerfa = {row.cerfa_ref: row for row in d.cerfa}
    assert cerfa["5.1"].value == 12.0 and cerfa["5.1"].computed
    assert cerfa["3.3"].value == LANNION["parcel"]["contenance"]
    # Mode gabarit assumé (pas de clé API dans cet environnement).
    assert d.notice_source == "template"
    assert "abri de jardin" in d.notice_fr
    # Pièces : DP1/DP2 prêtes, DP3-5 « bientot », photos prêtes.
    status = {p.code: p.status for p in d.pieces}
    assert status["DP1"] == "pret" and status["DP2"] == "pret"
    assert status["DP3"] == status["DP4"] == status["DP5"] == "bientot"
    assert status["DP6"] == status["DP7"] == status["DP8"] == "pret"
    assert not d.coherence  # déclaré 12, dessiné 12 : aucun écart
    # Provenances exposées au frontend.
    assert d.field_sources["emprise_m2"] == "user"


@pytest.mark.usefixtures("seeded", "offline")
def test_seeded_mismatch_produces_coherence_diff(monkeypatch):
    # Défaut semé : CERFA déclare 12 m², plan dessine 5×3 = 15 m².
    s = make_session(monkeypatch, declared=12.0, drawn=(5.0, 3.0))
    d = assemble_dossier(s)
    assert len(d.coherence) == 1
    diff = d.coherence[0]
    assert diff.cerfa_value == 12.0 and diff.plan_value == pytest.approx(15.0, abs=0.01)
    assert diff.delta == pytest.approx(3.0, abs=0.02)
    assert "Incohérence" in diff.message_fr


@pytest.mark.usefixtures("seeded", "offline")
def test_every_surface_traces_to_python_computation(monkeypatch):
    """Gate M6 : chaque valeur numérique du payload provient d'un calcul Python
    identifiable — géométrie shapely (dessiné) ou état validé (déclaré)."""
    s = make_session(monkeypatch)
    d = assemble_dossier(s)
    fields = get_fields(s)
    computed = compute_values(s)
    from grue.placement import require_placement

    _, placement_result = require_placement(s)

    for row in d.cerfa:
        if not isinstance(row.value, (int, float)) or isinstance(row.value, bool):
            continue
        traced = (
            row.value == computed.emprise_projet_m2
            or row.value == computed.surface_plancher_creee_m2
            or row.value == computed.surface_existante_m2
            or row.value == computed.surface_totale_apres_m2
            or row.value == placement_result.emprise_m2
            or any(
                data["value"] == row.value and data["source"] in {"user", "agent"}
                for data in fields.values()
            )
            or row.value == d.parcel.contenance_m2
        )
        assert traced, f"valeur non traçable : {row.cerfa_ref} = {row.value}"
        assert row.computed, f"valeur numérique non marquée computed : {row.cerfa_ref}"


def test_coherence_helper_tolerance():
    from grue.contract import ComputedValues

    fields = {"emprise_m2": {"value": 12.0, "source": "user"}}
    close = ComputedValues(emprise_projet_m2=12.3)
    far = ComputedValues(emprise_projet_m2=15.0)
    assert compute_coherence(fields, close) == []
    diffs = compute_coherence(fields, far)
    assert len(diffs) == 1 and diffs[0].delta == 3.0


@pytest.mark.usefixtures("seeded", "offline")
def test_redacteur_without_key_and_without_fallback_fails_loudly(monkeypatch):
    from grue.errors import AgentUnavailable

    s = make_session(monkeypatch)
    monkeypatch.delenv("GRUE_AGENT_FALLBACK", raising=False)
    with pytest.raises(AgentUnavailable):
        assemble_dossier(s)
