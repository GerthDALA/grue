"""Conversions WGS84 ⇄ Lambert-93 (EPSG:2154).

Tout calcul métrique (surfaces, distances, plans) se fait en Lambert-93 ;
le WGS84 n'existe qu'aux bords de l'API (règle du brief §3).
"""

from __future__ import annotations

from functools import lru_cache

from pyproj import Transformer
from shapely.geometry import shape, mapping
from shapely.ops import transform as shp_transform


@lru_cache(maxsize=1)
def _to_l93() -> Transformer:
    return Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)


@lru_cache(maxsize=1)
def _to_wgs84() -> Transformer:
    return Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True)


def lonlat_to_l93(lon: float, lat: float) -> tuple[float, float]:
    return _to_l93().transform(lon, lat)


def l93_to_lonlat(x: float, y: float) -> tuple[float, float]:
    return _to_wgs84().transform(x, y)


def geojson_to_l93_geom(geojson: dict):
    """GeoJSON WGS84 → géométrie shapely en Lambert-93."""
    return shp_transform(_to_l93().transform, shape(geojson))


def l93_geom_to_geojson(geom) -> dict:
    """Géométrie shapely Lambert-93 → GeoJSON WGS84."""
    return mapping(shp_transform(_to_wgs84().transform, geom))
