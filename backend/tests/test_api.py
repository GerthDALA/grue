"""M7/M8 — API bout en bout : contrat §7, erreurs françaises, PDF A4, waitlist."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from grue.seeds import SHOWCASE_ADDRESSES

LANNION = SHOWCASE_ADDRESSES[0]


@pytest.fixture
def client(seeded, offline, monkeypatch):
    monkeypatch.setenv("GRUE_AGENT_FALLBACK", "template")
    from grue.main import create_app

    return TestClient(create_app(), raise_server_exceptions=False)


def jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (900, 700), (160, 150, 140)).save(buf, format="JPEG")
    return buf.getvalue()


def full_flow(client: TestClient) -> str:
    session = client.post("/api/session").json()["session_id"]
    resolved = client.get("/api/resolve", params={"address": LANNION["query"], "session": session})
    assert resolved.status_code == 200
    for field, value in (("archetype", "abri"), ("emprise_m2", 12.0)):
        assert client.put("/api/fields", json={"session_id": session, "field": field, "value": value}).status_code == 200
    placement = client.put(
        "/api/placement",
        json={
            "session_id": session,
            "anchor_lat": LANNION["lat"],
            "anchor_lon": LANNION["lon"],
            "rotation_deg": -LANNION["parcel"]["bearing_deg"],
            "width_m": 4.0,
            "length_m": 3.0,
        },
    )
    assert placement.status_code == 200
    for role in ("dp6", "dp7", "dp8"):
        up = client.post(
            "/api/photos",
            data={"session_id": session, "role": role},
            files={"file": (f"{role}.jpg", jpeg(), "image/jpeg")},
        )
        assert up.status_code == 200, up.text
    return session


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_full_session_to_pdf_flow(client):
    session = full_flow(client)

    dossier = client.get("/api/dossier", params={"session": session}).json()
    assert dossier["determination"]["verdict"] == "DP"
    assert dossier["parcel"]["synthetic"] is True
    assert {p["code"] for p in dossier["pieces"]} == {f"DP{i}" for i in range(1, 9)}

    verdict = client.post("/api/instructeur", json={"session_id": session}).json()
    assert verdict["score"] >= 85 and verdict["decision"] == "favorable"

    pdf = client.get("/api/packet.pdf", params={"session": session})
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:5] == b"%PDF-"
    assert len(pdf.content) > 30_000  # couverture + plans + photos + lettre


def test_pdf_pages_are_a4(client):
    session = full_flow(client)
    pdf = client.get("/api/packet.pdf", params={"session": session}).content
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) >= 7  # couverture, DP1, DP2, CERFA, notice, 3 photos, lettre
    for page in reader.pages:
        box = page.mediabox
        assert round(float(box.width)) == 595 and round(float(box.height)) == 842  # A4 en points


def test_placement_returns_distances_and_notes(client):
    session = full_flow(client)
    result = client.put(
        "/api/placement",
        json={
            "session_id": session,
            "anchor_lat": LANNION["lat"],
            "anchor_lon": LANNION["lon"],
            "rotation_deg": -LANNION["parcel"]["bearing_deg"],
            "width_m": 4.0,
            "length_m": 3.0,
        },
    ).json()
    assert result["min_boundary_distance_m"] == pytest.approx(8.75, abs=0.05)
    assert result["conformity_notes_fr"]


def test_tiles_served_with_synthetic_header(client):
    from grue.geo.tiles import lonlat_to_tile

    x, y = lonlat_to_tile(LANNION["lon"], LANNION["lat"], 16)
    tile = client.get(f"/api/tiles/plan/16/{x}/{y}")
    assert tile.status_code == 200
    assert tile.headers["content-type"] == "image/png"
    assert tile.headers["x-grue-synthetic"] == "1"


def test_error_payloads_are_french(client):
    missing = client.get("/api/resolve", params={"address": "9 impasse inconnue 99999 Ailleurs", "session": "inexistante"})
    assert missing.status_code == 404
    body = missing.json()
    assert set(body) == {"code", "error_fr", "action_fr"}
    assert "Session" in body["error_fr"]

    session = client.post("/api/session").json()["session_id"]
    offline_miss = client.get(
        "/api/resolve", params={"address": "9 impasse inconnue 99999 Ailleurs", "session": session}
    )
    assert offline_miss.status_code == 503
    assert "hors ligne" in offline_miss.json()["error_fr"]
    assert "make preload" in offline_miss.json()["action_fr"]


def test_waitlist_returns_real_position(client):
    r1 = client.post("/api/waitlist", json={"email": "a@ex.fr", "project_type": "abri"})
    r2 = client.post("/api/waitlist", json={"email": "b@ex.fr", "project_type": "piscine", "commune": "Lannion"})
    assert r1.json() == {"position": 1}
    assert r2.json() == {"position": 2}
    # Idempotent : même e-mail → même position, pas de doublon.
    assert client.post("/api/waitlist", json={"email": "a@ex.fr", "project_type": "abri"}).json() == {"position": 1}
    bad = client.post("/api/waitlist", json={"email": "pas-un-email", "project_type": "abri"})
    assert bad.status_code == 422
    assert "e-mail" in bad.json()["error_fr"]


def test_chat_without_api_key_fails_with_actionable_french_error(client):
    session = client.post("/api/session").json()["session_id"]
    resp = client.post("/api/chat", json={"session_id": session, "message": "Bonjour"})
    assert resp.status_code == 503
    body = resp.json()
    assert body["code"] == "agent_indisponible"
    assert "ANTHROPIC_API_KEY" in body["action_fr"]
