"""Jeu d'amorçage SYNTHÉTIQUE, explicitement étiqueté (`make seed-sample`).

Contexte : l'environnement de build de ce dépôt n'a pas d'accès réseau vers
api-adresse.data.gouv.fr / apicarto.ign.fr (politique réseau). Pour développer,
tester et générer les fixtures hors ligne, ce module insère dans le cache HTTP
des réponses à la forme exacte des APIs réelles, mais aux géométries inventées.

Chaque entrée est marquée `synthetic=1` en base ; la ParcelCard qui en découle
porte `synthetic: true` jusqu'au frontend. Rien n'est fabriqué en silence.

Sur une machine avec réseau, `make preload` remplace ces entrées par les
réponses réelles des adresses vitrines (Lannion 22300, Épinal 88000).
"""

from __future__ import annotations

import json
import math

from .cache import put_cache_entry
from .config import get_settings
from .geo.apicarto import _point_geom
from .geo.crs import l93_to_lonlat, lonlat_to_l93
from .geo.tiles import lonlat_to_tile, wmts_params

SHOWCASE_ADDRESSES = [
    {
        "query": "10 Rue de Kérampont 22300 Lannion",
        "label": "10 Rue de Kérampont 22300 Lannion",
        "citycode": "22113",
        "city": "Lannion",
        "postcode": "22300",
        "lon": -3.45846,
        "lat": 48.73262,
        "parcel": {"section": "AB", "numero": "0123", "contenance": 645, "width": 21.5, "depth": 30.0, "bearing_deg": 12.0},
        "zone": {
            "libelle": "UC",
            "typezone": "U",
            "libelong": "Zone urbaine dense de centre-ville",
            "partition": "DU_22113",
        },
    },
    {
        "query": "8 Rue Aristide Briand 88000 Épinal",
        "label": "8 Rue Aristide Briand 88000 Épinal",
        "citycode": "88160",
        "city": "Épinal",
        "postcode": "88000",
        "lon": 6.44921,
        "lat": 48.17436,
        "parcel": {"section": "BD", "numero": "0456", "contenance": 812, "width": 24.0, "depth": 34.0, "bearing_deg": -8.0},
        "zone": {
            "libelle": "UB",
            "typezone": "U",
            "libelong": "Zone urbaine résidentielle",
            "partition": "DU_88160",
        },
    },
]


def _parcel_polygon_wgs84(lon: float, lat: float, width: float, depth: float, bearing_deg: float) -> list[list[float]]:
    """Quadrilatère de parcelle (SYNTHÉTIQUE) centré sur le point géocodé."""
    cx, cy = lonlat_to_l93(lon, lat)
    theta = math.radians(bearing_deg)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    ring = []
    for dx, dy in [(-width / 2, -depth / 2), (width / 2, -depth / 2), (width / 2, depth / 2), (-width / 2, depth / 2), (-width / 2, -depth / 2)]:
        x = cx + dx * cos_t - dy * sin_t
        y = cy + dx * sin_t + dy * cos_t
        ring.append([round(v, 7) for v in l93_to_lonlat(x, y)])
    return ring


def _ban_body(entry: dict) -> bytes:
    feature = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [entry["lon"], entry["lat"]]},
        "properties": {
            "label": entry["label"],
            "score": 0.97,
            "citycode": entry["citycode"],
            "city": entry["city"],
            "postcode": entry["postcode"],
            "type": "housenumber",
            "context": "démo synthétique",
        },
    }
    return json.dumps(
        {"type": "FeatureCollection", "version": "draft", "features": [feature],
         "attribution": "SYNTHÉTIQUE (seed Grue) — forme BAN", "licence": "demo"},
        ensure_ascii=False,
    ).encode("utf-8")


def _cadastre_body(entry: dict) -> bytes:
    p = entry["parcel"]
    ring = _parcel_polygon_wgs84(entry["lon"], entry["lat"], p["width"], p["depth"], p["bearing_deg"])
    dep, com = entry["citycode"][:2], entry["citycode"][2:]
    feature = {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [ring]},
        "properties": {
            "idu": f"{entry['citycode']}000{p['section']}{p['numero']}",
            "code_dep": dep,
            "code_com": com,
            "com_abs": "000",
            "section": p["section"],
            "numero": p["numero"],
            "contenance": p["contenance"],
            "nom_com": entry["city"],
        },
    }
    return json.dumps(
        {"type": "FeatureCollection", "features": [feature],
         "attribution": "SYNTHÉTIQUE (seed Grue) — forme API Carto cadastre"},
        ensure_ascii=False,
    ).encode("utf-8")


def _gpu_body(entry: dict) -> bytes:
    z = entry["zone"]
    feature = {
        "type": "Feature",
        "geometry": None,
        "properties": {
            "libelle": z["libelle"],
            "libelong": z["libelong"],
            "typezone": z["typezone"],
            "partition": z["partition"],
            "insee": entry["citycode"],
        },
    }
    return json.dumps(
        {"type": "FeatureCollection", "features": [feature],
         "attribution": "SYNTHÉTIQUE (seed Grue) — forme API Carto GPU"},
        ensure_ascii=False,
    ).encode("utf-8")


def _synthetic_tile_png(label: str, shade: int) -> bytes:
    """Tuile PNG 256×256 de démonstration (quadrillage + teinte), clairement artificielle."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (256, 256), (232, 236, shade))
    draw = ImageDraw.Draw(img)
    for i in range(0, 257, 32):
        draw.line([(i, 0), (i, 256)], fill=(205, 210, 215))
        draw.line([(0, i), (256, i)], fill=(205, 210, 215))
    draw.text((8, 8), f"TUILE DÉMO\n{label}", fill=(120, 128, 140))
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def seed_all(with_tiles: bool = True, tile_radius: int = 2) -> int:
    """Insère toutes les entrées synthétiques dans le cache. Retourne le nombre d'entrées."""
    settings = get_settings()
    count = 0
    for entry in SHOWCASE_ADDRESSES:
        put_cache_entry(
            settings.ban_url,
            {"q": entry["query"], "limit": 1},
            200,
            "application/json",
            _ban_body(entry),
            synthetic=True,
        )
        geom = _point_geom(entry["lon"], entry["lat"])
        put_cache_entry(
            f"{settings.apicarto_url}/cadastre/parcelle",
            {"geom": geom},
            200,
            "application/json",
            _cadastre_body(entry),
            synthetic=True,
        )
        put_cache_entry(
            f"{settings.apicarto_url}/gpu/zone-urba",
            {"geom": geom},
            200,
            "application/json",
            _gpu_body(entry),
            synthetic=True,
        )
        count += 3
        if with_tiles:
            # Zooms alignés sur les cadres DP1 (plans/dp1.py) + un zoom de carte interactive.
            for layer, zooms in (("plan", (15, 16)), ("ortho", (16, 18))):
                for z in zooms:
                    cx, cy = lonlat_to_tile(entry["lon"], entry["lat"], z)
                    for x in range(cx - tile_radius, cx + tile_radius + 1):
                        for y in range(cy - tile_radius, cy + tile_radius + 1):
                            url, params = wmts_params(layer, z, x, y)
                            put_cache_entry(
                                url,
                                params,
                                200,
                                "image/png",
                                _synthetic_tile_png(f"{layer} z{z} {x}/{y}", 240 if layer == "plan" else 214),
                                synthetic=True,
                            )
                            count += 1
    return count
