"""DP1 — Plan de situation : deux extraits cadrés (contexte + rapproché),
composés côté serveur depuis les tuiles en cache + surcouche parcelle.

Les tuiles proviennent exclusivement du cache (proxy /api/tiles) : la pièce se
génère hors ligne dès lors que `make preload` (ou le jeu d'amorçage étiqueté)
a rempli le cache. Un cache-miss échoue bruyamment (CacheMissOffline/Upstream).
"""

from __future__ import annotations

import base64
import math
from datetime import date

from ..contract import ParcelCard
from ..geo.tiles import get_tile, lonlat_to_tile
from . import svgkit as k

FRAME_W_MM = 170.0
FRAME_H_MM = 100.0
FRAME_PX_W = 768  # mosaïque 3×3 de tuiles 256 px
FRAME_PX_H = 512  # recadrage vertical centré

FRAMES = [
    {"zoom": 15, "layer": "plan", "label": "Extrait large — situation dans la commune"},
    {"zoom": 18, "layer": "ortho", "label": "Extrait rapproché — terrain et abords"},
]


def _global_px(lon: float, lat: float, z: int) -> tuple[float, float]:
    n = 256 * (2**z)
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def _approx_scale_denominator(lat: float, z: int) -> int:
    m_per_px = 156543.03392 * math.cos(math.radians(lat)) / (2**z)
    denom = m_per_px / 0.000264583  # 1 px CSS = 0,264583 mm
    return int(round(denom, -2))


def _frame_svg(card: ParcelCard, zoom: int, layer: str, x0_mm: float, y0_mm: float) -> str:
    cx, cy = lonlat_to_tile(card.lon, card.lat, zoom)
    origin_px = ((cx - 1) * 256, (cy - 1) * 256)

    tiles: list[str] = []
    for tx in range(cx - 1, cx + 2):
        for ty in range(cy - 1, cy + 2):
            tile = get_tile(layer, zoom, tx, ty)
            uri = "data:" + tile.content_type.split(";")[0] + ";base64," + base64.b64encode(tile.body).decode()
            tiles.append(
                f'<image x="{(tx * 256 - origin_px[0])}" y="{(ty * 256 - origin_px[1])}" '
                f'width="256" height="256" href="{uri}"/>'
            )

    # Surcouche parcelle + repère, en pixels Web Mercator locaux à la mosaïque.
    ring = card.parcel_geojson["coordinates"][0]
    pts = []
    for lon, lat in ring:
        gx, gy = _global_px(lon, lat, zoom)
        pts.append(f"{gx - origin_px[0]:.1f},{gy - origin_px[1]:.1f}")
    ccx, ccy = _global_px(card.lon, card.lat, zoom)
    lx, ly = ccx - origin_px[0], ccy - origin_px[1]
    overlay = (
        f'<polygon points="{" ".join(pts)}" fill="rgba(179,84,30,0.18)" '
        'stroke="#b3541e" stroke-width="3"/>'
        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="6" fill="#b3541e" stroke="white" stroke-width="2"/>'
    )

    # Recadrage vertical centré sur la parcelle : viewBox 768×512 autour du centre.
    view_y = max(0, min(768 - FRAME_PX_H, ly - FRAME_PX_H / 2))
    inner = (
        f'<svg x="{x0_mm}" y="{y0_mm}" width="{FRAME_W_MM}" height="{FRAME_H_MM}" '
        f'viewBox="0 {view_y:.0f} {FRAME_PX_W} {FRAME_PX_H}" preserveAspectRatio="xMidYMid slice">'
        + "".join(tiles)
        + overlay
        + "</svg>"
    )
    frame_border = (
        f'<rect x="{x0_mm}" y="{y0_mm}" width="{FRAME_W_MM}" height="{FRAME_H_MM}" '
        'fill="none" stroke="#22303f" stroke-width="0.5"/>'
    )
    return inner + frame_border


def build_dp1_svg(card: ParcelCard) -> str:
    body: list[str] = []
    x0 = (k.A4_W_MM - FRAME_W_MM) / 2
    y = k.MARGIN_MM + 6
    for frame in FRAMES:
        body.append(
            k.text(x0, y - 1.5, frame["label"], size=3.2, fill="#22303f", font_weight="bold")
        )
        body.append(_frame_svg(card, frame["zoom"], frame["layer"], x0, y))
        body.append(
            k.text(
                x0 + FRAME_W_MM,
                y + FRAME_H_MM + 3.4,
                f"≈ 1:{_approx_scale_denominator(card.lat, frame['zoom'])}",
                size=2.8,
                anchor="end",
                fill="#5d6771",
            )
        )
        y += FRAME_H_MM + 12

    body.append(k.north_arrow(k.A4_W_MM - k.MARGIN_MM - 6, k.MARGIN_MM + 10, size_mm=7))
    body.append(
        k.title_block(
            [
                ("Adresse", card.address_label),
                ("Parcelle", f"{card.section} {card.numero} ({card.parcel_id})"),
                ("Commune", f"{card.commune} ({card.citycode})"),
                ("Date", date.today().strftime("%d/%m/%Y")),
            ],
            "DP1",
            "Plan de situation du terrain",
        )
    )
    if card.synthetic:
        body.append(
            k.text(
                k.A4_W_MM / 2,
                y + 2,
                "FONDS DE CARTE DE DÉMONSTRATION (tuiles synthétiques)",
                size=2.8,
                anchor="middle",
                fill="#8a93a0",
            )
        )
    return k.svg_document("".join(body), "DP1 — Plan de situation")
