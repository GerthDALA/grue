"""Géométrie déterministe (shapely, Lambert-93).

Toutes les surfaces et distances du produit sortent d'ici — jamais d'un LLM
(règle du brief §2/§3). Les distances aux limites séparatives sont calculées
perpendiculairement, arête de parcelle par arête de parcelle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import LineString, Point, Polygon

from .crs import lonlat_to_l93


@dataclass
class EdgeDistance:
    """Distance minimale entre le projet et une arête de la limite de parcelle."""

    edge_index: int
    distance_m: float
    point_on_project: tuple[float, float]  # L93
    point_on_boundary: tuple[float, float]  # L93


def placement_rectangle_l93(
    anchor_lon: float,
    anchor_lat: float,
    width_m: float,
    length_m: float,
    rotation_deg: float,
) -> Polygon:
    """Rectangle du projet : ancre = centre, rotation horaire depuis le nord (degrés)."""
    cx, cy = lonlat_to_l93(anchor_lon, anchor_lat)
    hw, hl = width_m / 2.0, length_m / 2.0
    theta = math.radians(-rotation_deg)  # rotation horaire écran → trigonométrique
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    corners = []
    for dx, dy in [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]:
        corners.append((cx + dx * cos_t - dy * sin_t, cy + dx * sin_t + dy * cos_t))
    return Polygon(corners)


def parcel_edges(parcel: Polygon) -> list[LineString]:
    coords = list(parcel.exterior.coords)
    return [LineString([coords[i], coords[i + 1]]) for i in range(len(coords) - 1)]


def boundary_distances(project: Polygon, parcel: Polygon, max_edges: int = 4) -> list[EdgeDistance]:
    """Distances minimales projet → arêtes de parcelle, triées, arêtes les plus proches d'abord.

    Les arêtes quasi colinéaires consécutives ne sont pas fusionnées : chaque segment
    cadastral compte. On déduplique en revanche les distances quasi identiques portées
    par le même point du projet (coins de parcelle).
    """
    results: list[EdgeDistance] = []
    for i, edge in enumerate(parcel_edges(parcel)):
        d = project.distance(edge)
        # Points les plus proches pour tracer la cote sur le plan.
        p_proj = project.exterior.interpolate(project.exterior.project(edge.centroid))
        # shapely nearest points:
        from shapely.ops import nearest_points

        p_on_project, p_on_edge = nearest_points(project, edge)
        results.append(
            EdgeDistance(
                edge_index=i,
                distance_m=round(d, 3),
                point_on_project=(p_on_project.x, p_on_project.y),
                point_on_boundary=(p_on_edge.x, p_on_edge.y),
            )
        )
    results.sort(key=lambda e: e.distance_m)
    # Dédoublonnage : deux arêtes partageant le même sommet donnent la même distance.
    unique: list[EdgeDistance] = []
    for r in results:
        if any(
            abs(r.distance_m - u.distance_m) < 1e-6
            and Point(r.point_on_boundary).distance(Point(u.point_on_boundary)) < 0.01
            for u in unique
        ):
            continue
        unique.append(r)
        if len(unique) >= max_edges:
            break
    return unique


def polygon_area_m2(poly: Polygon) -> float:
    return round(poly.area, 2)


def project_inside_parcel(project: Polygon, parcel: Polygon, tolerance_m: float = 0.05) -> bool:
    return parcel.buffer(tolerance_m).contains(project)
