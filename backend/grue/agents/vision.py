"""Vision — analyse des photos du Greffier.

Extrait matériaux/couleurs vers `brief.materials.existing` (source="vision") et
produit une `quality_note_fr` par photo (angle/flou/cadrage) — consultative,
jamais bloquante.

LA VISION NE MESURE JAMAIS : le schéma structuré ci-dessous ne contient aucun
champ dimensionnel (rejet au niveau du schéma), et la couche d'état refuse de
toute façon l'écriture d'une dimension avec source="vision".
"""

from __future__ import annotations

import base64
import io

from ..errors import AgentUnavailable
from . import client

# Schéma volontairement SANS champ dimensionnel : une photo ne peut pas produire
# de mesure, quelle que soit la sortie du modèle.
_SCHEMA = {
    "type": "object",
    "properties": {
        "materials": {"type": "array", "items": {"type": "string"}},
        "colors": {"type": "array", "items": {"type": "string"}},
        "quality_note_fr": {"type": "string"},
    },
    "required": ["materials", "colors", "quality_note_fr"],
    "additionalProperties": False,
}

_SYSTEM = """Tu analyses une photo jointe à un dossier de déclaration préalable de travaux.

Retourne uniquement :
- materials : matériaux visibles de l'existant (ex. « enduit blanc », « ardoise », « menuiserie PVC »)
- colors : couleurs dominantes des façades/toitures visibles
- quality_note_fr : UNE phrase en français sur la qualité de la photo pour un
  dossier (angle, netteté, cadrage) — consultative, jamais bloquante.

INTERDIT : toute estimation de dimension, surface, hauteur ou distance.
La photo ne mesure rien."""


def _media_type(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def analyze_photo(data: bytes) -> dict:
    """→ {materials, colors, quality_note_fr, analysis_source}."""
    try:
        raw = client.complete_structured(
            system=_SYSTEM,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": _media_type(data),
                                "data": base64.standard_b64encode(data).decode(),
                            },
                        },
                        {"type": "text", "text": "Analyse cette photo pour le dossier DP."},
                    ],
                }
            ],
            schema=_SCHEMA,
        )
        return {
            "materials": [str(m) for m in raw.get("materials", [])][:8],
            "colors": [str(c) for c in raw.get("colors", [])][:6],
            "quality_note_fr": str(raw.get("quality_note_fr", "")).strip()
            or "Photo reçue.",
            "analysis_source": "vision",
        }
    except AgentUnavailable:
        return _heuristic_note(data)


def _heuristic_note(data: bytes) -> dict:
    """Sans clé API : note qualité heuristique, déterministe et assumée comme telle."""
    from PIL import Image, ImageStat

    notes: list[str] = []
    try:
        img = Image.open(io.BytesIO(data))
        w, h = img.size
        if min(w, h) < 600:
            notes.append("résolution faible pour un dossier (moins de 600 px)")
        brightness = ImageStat.Stat(img.convert("L")).mean[0]
        if brightness < 60:
            notes.append("photo sombre")
        elif brightness > 215:
            notes.append("photo surexposée")
        ratio = max(w, h) / max(1, min(w, h))
        if ratio > 2.2:
            notes.append("cadrage très allongé, préférez un plan d'ensemble")
    except Exception:
        notes.append("format d'image non analysable")
    detail = " ; ".join(notes) if notes else "netteté et cadrage non vérifiés"
    return {
        "materials": [],
        "colors": [],
        "quality_note_fr": f"Contrôle automatique (sans IA) : {detail}.",
        "analysis_source": "heuristique",
    }
