"""Préchargement du cache avec les VRAIES APIs (make preload) — machine avec réseau.

Remplace les entrées synthétiques par les réponses réelles pour les adresses
vitrines (BAN, API Carto cadastre/GPU, tuiles IGN autour de chaque parcelle),
et rend la démo résiliente hors ligne (DEMO_OFFLINE=1).

Usage : .venv/bin/python scripts/preload.py [adresse supplémentaire ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from grue.db import get_conn  # noqa: E402
from grue.geo import apicarto, ban  # noqa: E402
from grue.geo.tiles import get_tile, lonlat_to_tile  # noqa: E402
from grue.seeds import SHOWCASE_ADDRESSES  # noqa: E402

TILE_PLANS = (("plan", 15), ("plan", 16), ("ortho", 16), ("ortho", 18))
TILE_RADIUS = 3


def purge_synthetic() -> int:
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) AS n FROM http_cache WHERE synthetic = 1").fetchone()["n"]
    conn.execute("DELETE FROM http_cache WHERE synthetic = 1")
    conn.commit()
    return n


def preload_address(query: str) -> None:
    print(f"— {query}")
    geo = ban.geocode(query)
    print(f"  BAN : {geo.label} (INSEE {geo.citycode})")
    parcel = apicarto.fetch_parcel(geo.lon, geo.lat)
    print(f"  parcelle : {parcel.parcel_id} ({parcel.contenance_m2} m²)")
    zone = apicarto.fetch_zone(geo.lon, geo.lat)
    print(f"  zone : {zone.zone_code} ({zone.zone_type}, partition {zone.partition})")
    tiles = 0
    for layer, z in TILE_PLANS:
        cx, cy = lonlat_to_tile(geo.lon, geo.lat, z)
        for x in range(cx - TILE_RADIUS, cx + TILE_RADIUS + 1):
            for y in range(cy - TILE_RADIUS, cy + TILE_RADIUS + 1):
                get_tile(layer, z, x, y)
                tiles += 1
    print(f"  tuiles : {tiles} en cache")


def main() -> None:
    purged = purge_synthetic()
    if purged:
        print(f"{purged} entrées synthétiques purgées du cache.")
    queries = [e["query"] for e in SHOWCASE_ADDRESSES] + sys.argv[1:]
    for query in queries:
        preload_address(query)
    print("préchargement terminé — la démo peut tourner avec DEMO_OFFLINE=1.")


if __name__ == "__main__":
    main()
