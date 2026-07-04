"""Rédacteur — température 0. Entrée : brief gelé + extrait de corpus.

Sortie JSON stricte : notice descriptive (notice_fr) + libellés descriptifs.
Le mapping CERFA 13703 numérique est calculé de façon DÉTERMINISTE en Python
(dossier/assemble.py) ; toute surface produite par l'agent est écrasée par les
valeurs calculées avant stockage (règle §2.3 du brief).

Sans clé API et avec GRUE_AGENT_FALLBACK=template : notice assemblée depuis des
gabarits déterministes, marquée notice_source="template" (jamais silencieux).
"""

from __future__ import annotations

from ..config import get_settings
from ..errors import AgentUnavailable
from ..rules.corpus import load_corpus
from . import client

_SCHEMA = {
    "type": "object",
    "properties": {
        "notice_fr": {"type": "string"},
        "description_travaux_fr": {"type": "string"},
        "materiaux_couleurs_fr": {"type": "string"},
    },
    "required": ["notice_fr", "description_travaux_fr", "materiaux_couleurs_fr"],
    "additionalProperties": False,
}

_SYSTEM = """Tu es le Rédacteur de Grue. Tu rédiges la notice descriptive d'une
déclaration préalable de travaux (registre administratif français, sobre et précis).

Règles impératives :
- Appuie-toi UNIQUEMENT sur le brief et l'extrait de corpus fournis ; ne cite
  jamais la loi de mémoire, cite les ids du corpus si utile.
- N'invente AUCUNE valeur : si une information manque, n'en parle pas.
- Les chiffres que tu écris seront de toute façon remplacés par les valeurs
  calculées par le système : ne fais aucun calcul.
- notice_fr : 2 à 4 paragraphes (état existant, projet, insertion/matériaux).
- description_travaux_fr : une phrase pour le cadre « courte description » du CERFA.
- materiaux_couleurs_fr : une phrase matériaux/couleurs.
"""

ARCHETYPE_LABELS_FR = {
    "abri": "construction d'un abri de jardin",
    "piscine": "création d'une piscine",
    "extension": "extension d'une construction existante",
    "cloture": "édification d'une clôture",
    "facade": "modification de façade ou de menuiseries",
}


def _brief_text(brief: dict, parcel_label: str) -> str:
    lines = [f"Terrain : {parcel_label}"]
    for field, data in sorted(brief.items()):
        lines.append(f"- {field} = {data['value']!r} [{data['source']}]")
    return "\n".join(lines)


def draft_notice(brief: dict, parcel_label: str, archetype: str | None) -> dict:
    """→ {notice_fr, description_travaux_fr, materiaux_couleurs_fr, notice_source}."""
    corpus_extract = load_corpus().extract_for(archetype)
    try:
        raw = client.complete_structured(
            system=_SYSTEM + "\n\nExtrait du corpus :\n" + corpus_extract,
            messages=[
                {
                    "role": "user",
                    "content": "Brief gelé du projet :\n" + _brief_text(brief, parcel_label),
                }
            ],
            schema=_SCHEMA,
            temperature=0,
            max_tokens=1500,
        )
        return {
            "notice_fr": str(raw.get("notice_fr", "")).strip(),
            "description_travaux_fr": str(raw.get("description_travaux_fr", "")).strip(),
            "materiaux_couleurs_fr": str(raw.get("materiaux_couleurs_fr", "")).strip(),
            "notice_source": "agent",
        }
    except AgentUnavailable:
        if get_settings().agent_fallback != "template":
            raise
        return _template_notice(brief, parcel_label, archetype)


def _template_notice(brief: dict, parcel_label: str, archetype: str | None) -> dict:
    """Repli déterministe assumé (marqué notice_source='template')."""

    def val(name, default=None):
        return brief.get(name, {}).get("value", default)

    label = ARCHETYPE_LABELS_FR.get(archetype or "", "travaux soumis à déclaration préalable")
    materiaux = val("materiaux_projet") or val("materiaux_existants") or "matériaux en harmonie avec l'existant"
    if isinstance(materiaux, list):
        materiaux = ", ".join(materiaux)
    couleur = val("couleur_projet")
    usage = val("usage_projet")

    paras = [
        f"Le présent dossier porte sur la {label}, sur le terrain sis {parcel_label}.",
    ]
    detail = []
    if val("largeur_m") and val("longueur_m"):
        detail.append(f"aux dimensions de {val('largeur_m')} m par {val('longueur_m')} m")
    if usage:
        detail.append(f"destiné à l'usage suivant : {usage}")
    if detail:
        paras.append("Le projet est implanté conformément au plan de masse joint, " + ", ".join(detail) + ".")
    else:
        paras.append("Le projet est implanté conformément au plan de masse joint (pièce DP2).")
    couleur_txt = f", teinte {couleur}" if couleur else ""
    paras.append(
        f"Matériaux et aspect extérieur : {materiaux}{couleur_txt}. "
        "L'insertion du projet dans son environnement est illustrée par les photographies jointes (pièces DP6 à DP8)."
    )
    return {
        "notice_fr": "\n\n".join(paras),
        "description_travaux_fr": label.capitalize() + ".",
        "materiaux_couleurs_fr": f"{materiaux}{couleur_txt}.".capitalize(),
        "notice_source": "template",
    }
