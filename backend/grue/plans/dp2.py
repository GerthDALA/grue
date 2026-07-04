"""DP2 — Plan de masse, SVG paramétrique déterministe.

Contenu : limite de parcelle, emprise du projet hachurée, cotations
(dimensions du projet + distances aux limites), flèche du nord, échelle
graphique, cartouche. Le SVG mesure juste à l'échelle affichée :
distance_mm = distance_m × 1000 / échelle.
"""

from __future__ import annotations

from datetime import date

from shapely.geometry import Polygon

from ..contract import ParcelCard, PlacementResult
from ..geo.crs import geojson_to_l93_geom
from ..geo.geometry import boundary_distances
from ..placement import PlacementInput, placement_rectangle_l93
from . import svgkit as k

DRAW_X0 = k.MARGIN_MM
DRAW_Y0 = k.MARGIN_MM
DRAW_W = k.A4_W_MM - 2 * k.MARGIN_MM
DRAW_H = k.A4_H_MM - 2 * k.MARGIN_MM - k.TITLE_BLOCK_H_MM - 6.0


class _Projector:
    """L93 (mètres) → page (mm), nord L93 vers le haut, dessin centré."""

    def __init__(self, bounds: tuple[float, float, float, float], scale: int) -> None:
        minx, miny, maxx, maxy = bounds
        self.scale = scale
        self.minx, self.maxy = minx, maxy
        w_mm = k.m_to_mm(maxx - minx, scale)
        h_mm = k.m_to_mm(maxy - miny, scale)
        self.ox = DRAW_X0 + (DRAW_W - w_mm) / 2
        self.oy = DRAW_Y0 + (DRAW_H - h_mm) / 2

    def pt(self, x: float, y: float) -> tuple[float, float]:
        return (
            self.ox + k.m_to_mm(x - self.minx, self.scale),
            self.oy + k.m_to_mm(self.maxy - y, self.scale),
        )


def build_dp2_svg(
    card: ParcelCard,
    placement: PlacementInput,
    result: PlacementResult,
) -> str:
    parcel = geojson_to_l93_geom(card.parcel_geojson)
    if parcel.geom_type == "MultiPolygon":
        parcel = max(parcel.geoms, key=lambda g: g.area)
    project: Polygon = placement_rectangle_l93(
        placement.anchor_lon,
        placement.anchor_lat,
        placement.width_m,
        placement.length_m,
        placement.rotation_deg,
    )

    pad = 3.0  # marge en mètres autour de la parcelle
    minx, miny, maxx, maxy = parcel.bounds
    bounds = (minx - pad, miny - pad, maxx + pad, maxy + pad)
    extent = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
    scale = k.pick_scale(extent, min(DRAW_W, DRAW_H))
    proj = _Projector(bounds, scale)

    body: list[str] = []

    # Limite de parcelle.
    parcel_pts = [proj.pt(x, y) for x, y in parcel.exterior.coords]
    body.append(
        k.polygon(parcel_pts, fill="#f4f6f8", stroke="#22303f", stroke_width="0.7")
    )
    # Emprise du projet, hachurée.
    project_pts = [proj.pt(x, y) for x, y in project.exterior.coords]
    body.append(
        k.polygon(project_pts, fill="url(#hachures)", stroke="#b3541e", stroke_width="0.6")
    )

    # Cotations du projet (largeur × longueur) sur deux côtés du rectangle.
    corners = list(project.exterior.coords)[:4]
    (c0, c1, c2, _c3) = [proj.pt(x, y) for x, y in corners]
    body.append(
        k.dimension_line(c0[0], c0[1], c1[0], c1[1], f"{placement.width_m:g} m")
    )
    body.append(
        k.dimension_line(c1[0], c1[1], c2[0], c2[1], f"{placement.length_m:g} m")
    )

    # Cotations des distances aux limites séparatives (recalculées ici même —
    # géométrie déterministe, pas de valeur recopiée d'ailleurs).
    for edge in boundary_distances(project, parcel, max_edges=3):
        if edge.distance_m < 0.05:
            continue  # implantation en limite : pas de cote
        p1 = proj.pt(*edge.point_on_project)
        p2 = proj.pt(*edge.point_on_boundary)
        body.append(
            k.dimension_line(p1[0], p1[1], p2[0], p2[1], f"{edge.distance_m:.2f} m")
        )

    # Habillage : flèche du nord + échelle graphique.
    body.append(k.north_arrow(k.A4_W_MM - k.MARGIN_MM - 10, DRAW_Y0 + 12))
    body.append(k.scale_bar(DRAW_X0 + 2, DRAW_Y0 + DRAW_H - 2, scale))
    body.append(
        k.text(DRAW_X0 + 2, DRAW_Y0 + 5, f"Échelle 1:{scale}", size=3.4, fill="#22303f")
    )

    body.append(
        k.title_block(
            [
                ("Adresse", card.address_label),
                ("Parcelle", f"{card.section} {card.numero} ({card.parcel_id})"),
                (
                    "Projet",
                    f"{placement.width_m:g} × {placement.length_m:g} m — emprise {result.emprise_m2:g} m²",
                ),
                ("Échelle / date", f"1:{scale} — {date.today().strftime('%d/%m/%Y')}"),
            ],
            "DP2",
            "Plan de masse des constructions",
        )
    )
    if card.synthetic:
        body.append(
            k.text(
                k.A4_W_MM / 2,
                DRAW_Y0 + DRAW_H + 4,
                "DONNÉES DE DÉMONSTRATION (géométrie synthétique)",
                size=2.8,
                anchor="middle",
                fill="#8a93a0",
            )
        )
    return k.svg_document("".join(body), "DP2 — Plan de masse")
