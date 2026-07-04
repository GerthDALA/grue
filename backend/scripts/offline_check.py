"""Gate M8 — « débranchez le réseau » : parcours vitrine intégral, cache seul.

Lance l'API en mémoire (TestClient) avec DEMO_OFFLINE=1 et déroule le parcours
complet pour chaque adresse vitrine : session → résolution → brief → placement
→ photos → tuiles → dossier → instructeur → PDF. Tout cache-miss ou toute
erreur fait échouer la passe.

Usage : DEMO_OFFLINE=1 GRUE_AGENT_FALLBACK=template .venv/bin/python scripts/offline_check.py
"""

from __future__ import annotations

import io
import os
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("DEMO_OFFLINE", "1")
os.environ.setdefault("GRUE_AGENT_FALLBACK", "template")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from grue.db import get_conn  # noqa: E402
from grue.geo.tiles import lonlat_to_tile  # noqa: E402
from grue.main import create_app  # noqa: E402
from grue.seeds import SHOWCASE_ADDRESSES, seed_all  # noqa: E402


def photo_bytes(color) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1024, 768), color).save(buf, format="JPEG")
    return buf.getvalue()


def check(response, step: str):
    if response.status_code >= 400:
        print(f"  ÉCHEC {step} : HTTP {response.status_code} {response.text[:300]}")
        raise SystemExit(1)
    print(f"  ok  {step}")
    return response


def run_flow(client: TestClient, entry: dict) -> None:
    print(f"— parcours vitrine : {entry['query']}")
    t0 = time.perf_counter()
    session = check(client.post("/api/session"), "POST /api/session").json()["session_id"]
    card = check(
        client.get("/api/resolve", params={"address": entry["query"], "session": session}),
        "GET  /api/resolve",
    ).json()
    assert card["citycode"] == entry["citycode"], "mauvaise commune"

    for field, value in (("archetype", "abri"), ("emprise_m2", 12.0)):
        check(
            client.put("/api/fields", json={"session_id": session, "field": field, "value": value}),
            f"PUT  /api/fields ({field})",
        )
    check(
        client.put(
            "/api/placement",
            json={
                "session_id": session,
                "anchor_lat": entry["lat"],
                "anchor_lon": entry["lon"],
                "rotation_deg": -entry["parcel"]["bearing_deg"],
                "width_m": 4.0,
                "length_m": 3.0,
            },
        ),
        "PUT  /api/placement",
    )
    for role, color in (("dp6", (150, 160, 140)), ("dp7", (170, 150, 130)), ("dp8", (140, 150, 170))):
        check(
            client.post(
                "/api/photos",
                data={"session_id": session, "role": role},
                files={"file": (f"{role}.jpg", photo_bytes(color), "image/jpeg")},
            ),
            f"POST /api/photos ({role})",
        )
    x, y = lonlat_to_tile(entry["lon"], entry["lat"], 16)
    check(client.get(f"/api/tiles/plan/16/{x}/{y}"), "GET  /api/tiles")
    dossier = check(client.get("/api/dossier", params={"session": session}), "GET  /api/dossier").json()
    assert dossier["determination"]["verdict"] == "DP", "verdict inattendu"
    verdict = check(
        client.post("/api/instructeur", json={"session_id": session}), "POST /api/instructeur"
    ).json()
    print(f"       score instructeur : {verdict['score']}/100 ({verdict['decision']})")
    pdf = check(client.get("/api/packet.pdf", params={"session": session}), "GET  /api/packet.pdf")
    assert pdf.content[:5] == b"%PDF-", "PDF invalide"
    print(f"       PDF : {len(pdf.content) // 1024} Ko — parcours en {time.perf_counter() - t0:.1f} s")


def main() -> None:
    row = get_conn().execute("SELECT COUNT(*) AS n FROM http_cache").fetchone()
    if row["n"] == 0:
        print("cache vide : amorçage avec le jeu synthétique étiqueté (make seed-sample)")
        os.environ["DEMO_OFFLINE"] = "0"
        seed_all()
        os.environ["DEMO_OFFLINE"] = "1"
    client = TestClient(create_app())
    check(client.get("/api/health"), "GET  /api/health")
    for entry in SHOWCASE_ADDRESSES:
        run_flow(client, entry)
    check(
        client.post(
            "/api/waitlist",
            json={"email": "demo@grue.example", "project_type": "abri", "commune": "Lannion"},
        ),
        "POST /api/waitlist",
    )
    print("\nPASSE HORS LIGNE RÉUSSIE — la démo tient sans réseau.")


if __name__ == "__main__":
    main()
