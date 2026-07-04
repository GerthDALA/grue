"""Briques SVG déterministes (paramétriques, produites par du code Python).

Aucun LLM ne produit jamais de SVG, de coordonnée ni de logique de dessin
(règle §2.2 du brief). Unités : millimètres sur page A4 portrait.
"""

from __future__ import annotations

import html

A4_W_MM = 210.0
A4_H_MM = 297.0
MARGIN_MM = 15.0
TITLE_BLOCK_H_MM = 34.0

SCALES = [100, 200, 250, 500, 1000]


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def pick_scale(extent_m: float, available_mm: float) -> int:
    """Plus petite échelle normalisée telle que l'emprise tient dans la zone de dessin."""
    for scale in SCALES:
        if extent_m * 1000.0 / scale <= available_mm:
            return scale
    return SCALES[-1]


def m_to_mm(meters: float, scale: int) -> float:
    return meters * 1000.0 / scale


def svg_document(body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{A4_W_MM}mm" height="{A4_H_MM}mm" '
        f'viewBox="0 0 {A4_W_MM} {A4_H_MM}" font-family="Helvetica, Arial, sans-serif">'
        f"<title>{esc(title)}</title>"
        '<defs>'
        '<pattern id="hachures" width="1.6" height="1.6" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)">'
        '<line x1="0" y1="0" x2="0" y2="1.6" stroke="#b3541e" stroke-width="0.45"/>'
        "</pattern>"
        "</defs>"
        f'<rect x="0" y="0" width="{A4_W_MM}" height="{A4_H_MM}" fill="white"/>'
        + body
        + "</svg>"
    )


def polyline(points_mm: list[tuple[float, float]], **style) -> str:
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points_mm)
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in style.items())
    return f'<polyline points="{pts}" {attrs}/>'


def polygon(points_mm: list[tuple[float, float]], **style) -> str:
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points_mm)
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in style.items())
    return f'<polygon points="{pts}" {attrs}/>'


def line(x1: float, y1: float, x2: float, y2: float, **style) -> str:
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in style.items())
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" {attrs}/>'


def text(x: float, y: float, content: str, size: float = 3.2, anchor: str = "start", **style) -> str:
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in style.items())
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" {attrs}>'
        f"{esc(content)}</text>"
    )


def north_arrow(cx: float, cy: float, size_mm: float = 9.0) -> str:
    h = size_mm
    return (
        f'<g stroke="#22303f" fill="none" stroke-width="0.5">'
        + polygon(
            [(cx, cy - h / 2), (cx - h / 4, cy + h / 2), (cx, cy + h / 4)],
            fill="#22303f",
            stroke="none",
        )
        + polygon(
            [(cx, cy - h / 2), (cx + h / 4, cy + h / 2), (cx, cy + h / 4)],
            fill="white",
            stroke="#22303f",
            stroke_width="0.4",
        )
        + text(cx, cy - h / 2 - 1.5, "N", size=3.6, anchor="middle", fill="#22303f")
        + "</g>"
    )


def scale_bar(x: float, y: float, scale: int, meters: float = 10.0) -> str:
    seg = m_to_mm(meters / 2.0, scale)
    return (
        '<g stroke="#22303f" stroke-width="0.4">'
        + f'<rect x="{x:.2f}" y="{y:.2f}" width="{seg:.2f}" height="1.6" fill="#22303f"/>'
        + f'<rect x="{x + seg:.2f}" y="{y:.2f}" width="{seg:.2f}" height="1.6" fill="white"/>'
        + text(x, y + 5.0, "0", size=2.6, fill="#22303f", stroke="none")
        + text(x + seg, y + 5.0, f"{meters / 2:g} m", size=2.6, anchor="middle", fill="#22303f", stroke="none")
        + text(x + 2 * seg, y + 5.0, f"{meters:g} m", size=2.6, anchor="middle", fill="#22303f", stroke="none")
        + "</g>"
    )


def title_block(rows: list[tuple[str, str]], piece_code: str, piece_title: str) -> str:
    """Cartouche normalisé en bas de page."""
    x0, y0 = MARGIN_MM, A4_H_MM - MARGIN_MM - TITLE_BLOCK_H_MM
    w = A4_W_MM - 2 * MARGIN_MM
    parts = [
        f'<rect x="{x0}" y="{y0}" width="{w}" height="{TITLE_BLOCK_H_MM}" fill="white" '
        'stroke="#22303f" stroke-width="0.6"/>',
        f'<rect x="{x0}" y="{y0}" width="34" height="{TITLE_BLOCK_H_MM}" fill="#22303f"/>',
        text(x0 + 17, y0 + 14, piece_code, size=8.0, anchor="middle", fill="white", font_weight="bold"),
        text(x0 + 17, y0 + 21, "Grue", size=3.4, anchor="middle", fill="#cfd8e3"),
        text(x0 + 40, y0 + 6.5, piece_title, size=4.0, font_weight="bold", fill="#22303f"),
    ]
    y = y0 + 12.5
    for label, value in rows:
        parts.append(text(x0 + 40, y, f"{label} : {value}", size=3.0, fill="#3c4652"))
        y += 4.6
    return "".join(parts)


def dimension_line(
    x1: float, y1: float, x2: float, y2: float, label: str
) -> str:
    """Cote : trait fin, extrémités en tirets, étiquette au milieu."""
    import math

    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
    if angle > 90 or angle < -90:
        angle += 180
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1.0
    tx, ty = -dy / norm * 1.2, dx / norm * 1.2
    return (
        '<g stroke="#b3541e" stroke-width="0.35">'
        + line(x1, y1, x2, y2, stroke_dasharray="1.2,0.8")
        + line(x1 - tx, y1 - ty, x1 + tx, y1 + ty)
        + line(x2 - tx, y2 - ty, x2 + tx, y2 + ty)
        + f'<text x="{mx:.2f}" y="{my - 1.2:.2f}" font-size="2.8" text-anchor="middle" '
        f'fill="#b3541e" stroke="none" transform="rotate({angle:.1f} {mx:.2f} {my:.2f})">'
        f"{esc(label)}</text>"
        + "</g>"
    )
