"""Proxy de tuiles IGN Géoplateforme (WMTS) avec cache disque agressif.

Le frontend n'appelle jamais l'IGN directement : GET /api/tiles/{layer}/{z}/{x}/{y}
sert depuis le cache SQLite, et les tuiles préchargées rendent la démo résiliente
hors ligne.
"""

from __future__ import annotations

import math

from ..cache import CachedResponse, cached_get
from ..config import get_settings
from ..errors import NotFoundError

LAYERS = {
    "ortho": {
        "layer": "ORTHOIMAGERY.ORTHOPHOTOS",
        "format": "image/jpeg",
        "style": "normal",
    },
    "plan": {
        "layer": "GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2",
        "format": "image/png",
        "style": "normal",
    },
}


def wmts_params(layer_key: str, z: int, x: int, y: int) -> tuple[str, dict]:
    if layer_key not in LAYERS:
        raise NotFoundError(
            f"Couche de tuiles inconnue : « {layer_key} ».",
            "Utilisez « ortho » ou « plan ».",
        )
    cfg = LAYERS[layer_key]
    params = {
        "SERVICE": "WMTS",
        "REQUEST": "GetTile",
        "VERSION": "1.0.0",
        "LAYER": cfg["layer"],
        "STYLE": cfg["style"],
        "FORMAT": cfg["format"],
        "TILEMATRIXSET": "PM",
        "TILEMATRIX": str(z),
        "TILEROW": str(y),
        "TILECOL": str(x),
    }
    return get_settings().wmts_url, params


def get_tile(layer_key: str, z: int, x: int, y: int) -> CachedResponse:
    url, params = wmts_params(layer_key, z, x, y)
    return cached_get(url, params, describe=f"tuile {layer_key} z{z}/{x}/{y}")


def lonlat_to_tile(lon: float, lat: float, z: int) -> tuple[int, int]:
    """WGS84 → indices de tuile Web Mercator (schéma XYZ/WMTS « PM »)."""
    n = 2**z
    xt = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    yt = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xt, yt


def tile_bounds_lonlat(x: int, y: int, z: int) -> tuple[float, float, float, float]:
    """Bornes (lon_min, lat_min, lon_max, lat_max) d'une tuile XYZ."""
    n = 2**z

    def lon(i: int) -> float:
        return i / n * 360.0 - 180.0

    def lat(i: int) -> float:
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * i / n))))

    return lon(x), lat(y + 1), lon(x + 1), lat(y)
