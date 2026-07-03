"""Moteur de détermination — pur, déterministe, testé à toutes les bornes.

`determine(brief, zoning)` évalue les prédicats machine du corpus contre les
métriques du projet. La phrase `verdict_fr` est assemblée depuis les gabarits
`verdict_template_fr` du corpus (contenu juridique = jamais généré par un LLM).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..contract import Determination
from .corpus import Corpus, CorpusEntry, load_corpus


@dataclass(frozen=True)
class RulesBrief:
    """Métriques minimales dont le moteur a besoin. Toutes calculées en Python."""

    archetype: str  # abri | piscine | extension | cloture | facade
    emprise_m2: float | None = None
    bassin_m2: float | None = None
    couverture_haute: bool = False  # couverture de piscine ≥ 1,80 m
    surface_creee_m2: float | None = None
    surface_existante_m2: float | None = None
    near_monument_500m: bool = False

    @property
    def surface_totale_apres_m2(self) -> float | None:
        if self.archetype != "extension" or self.surface_creee_m2 is None:
            return None
        return round((self.surface_existante_m2 or 0.0) + self.surface_creee_m2, 2)


@dataclass(frozen=True)
class RulesZoning:
    zone_type: str = "unknown"  # U | AU | A | N | unknown
    zone_code: str | None = None
    is_plu: bool = False
    protected: bool = False


_OPS = {
    "lt": lambda a, b: a < b,
    "lte": lambda a, b: a <= b,
    "gt": lambda a, b: a > b,
    "gte": lambda a, b: a >= b,
    "eq": lambda a, b: a == b,
}


def _metric_value(name: str, brief: RulesBrief) -> float | None:
    if name == "surface_totale_apres_m2":
        return brief.surface_totale_apres_m2
    return getattr(brief, name, None)


def _flag_value(name: str, brief: RulesBrief, zoning: RulesZoning) -> bool:
    if name == "near_monument_500m":
        return brief.near_monument_500m
    if name == "protected_zone":
        return zoning.protected
    if name == "is_plu":
        return zoning.is_plu
    if name == "couverture_haute":
        return brief.couverture_haute
    raise ValueError(f"Drapeau inconnu dans le corpus : {name}")


def _predicate_matches(pred: dict, brief: RulesBrief, zoning: RulesZoning) -> bool | None:
    """True/False si évaluable ; None si une métrique requise manque encore."""
    if "metric" in pred:
        value = _metric_value(pred["metric"], brief)
        if value is None:
            return None
        return _OPS[pred["op"]](value, pred["value"])
    if "flag" in pred:
        return _flag_value(pred["flag"], brief, zoning) == pred.get("equals", True)
    if "any_flag" in pred:
        return any(_flag_value(f, brief, zoning) for f in pred["any_flag"])
    if "zone_type" in pred:
        return zoning.zone_type == pred["zone_type"]
    if "not_zone_u_plu" in pred:
        return not (zoning.zone_type == "U" and zoning.is_plu)
    raise ValueError(f"Prédicat inconnu dans le corpus : {pred}")


def _entry_matches(entry: CorpusEntry, brief: RulesBrief, zoning: RulesZoning) -> bool:
    for pred in entry.conditions:
        result = _predicate_matches(pred, brief, zoning)
        if result is not True:
            return False
    return True


def _fmt(value: float | None) -> str:
    if value is None:
        return "?"
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _render_verdict_fr(entry: CorpusEntry, brief: RulesBrief, zoning: RulesZoning) -> str:
    template = entry.verdict_template_fr or entry.summary_fr
    return template.format(
        emprise_m2=_fmt(brief.emprise_m2),
        bassin_m2=_fmt(brief.bassin_m2),
        surface_creee_m2=_fmt(brief.surface_creee_m2),
        surface_totale_apres_m2=_fmt(brief.surface_totale_apres_m2),
        zone_code=zoning.zone_code or "?",
    )


def missing_metrics(brief: RulesBrief) -> list[str]:
    """Métriques encore nécessaires pour trancher (guide le Greffier)."""
    needed = {
        "abri": ["emprise_m2"],
        "piscine": ["bassin_m2"],
        "extension": ["surface_creee_m2", "surface_existante_m2"],
        "cloture": [],
        "facade": [],
    }.get(brief.archetype, [])
    return [m for m in needed if _metric_value(m, brief) is None]


def determine(
    brief: RulesBrief, zoning: RulesZoning, corpus: Corpus | None = None
) -> Determination:
    corpus = corpus or load_corpus()
    notes: list[str] = []

    # 1) Overrides (secteur protégé, architecte > 150 m²), par priorité croissante.
    for entry in corpus.overrides():
        if entry.conditions and _entry_matches(entry, brief, zoning):
            return Determination(
                verdict="DECLINE",
                verdict_fr=_render_verdict_fr(entry, brief, zoning),
                matched_rule_ids=[entry.id],
                confidence=entry.confidence,
                notes_fr=[entry.summary_fr],
            )

    # 2) Règles de l'archétype.
    candidates = corpus.rules_for(brief.archetype)
    if not candidates:
        raise ValueError(f"Archétype inconnu du corpus : {brief.archetype}")

    missing = missing_metrics(brief)
    if missing:
        return Determination(
            verdict="DP_RECOMMANDEE",
            verdict_fr=(
                "Détermination incomplète : il manque "
                + ", ".join(missing)
                + ". Complétez le projet pour obtenir le régime exact."
            ),
            matched_rule_ids=[],
            confidence="unverified",
            notes_fr=[f"Métriques manquantes : {', '.join(missing)}"],
        )

    matched = [e for e in candidates if _entry_matches(e, brief, zoning)]
    if not matched:
        raise ValueError(
            f"Aucune règle du corpus ne couvre ce cas ({brief.archetype}) — corpus incomplet."
        )
    if len(matched) > 1:
        raise ValueError(
            "Règles du corpus non mutuellement exclusives : "
            + ", ".join(e.id for e in matched)
        )
    entry = matched[0]

    if zoning.zone_type == "unknown":
        notes.append(
            "Zonage d'urbanisme non déterminé (commune possiblement au RNU ou GPU incomplet) : "
            "les seuils appliqués sont ceux du droit commun."
        )
    if entry.confidence == "unverified":
        notes.append(
            "Règle marquée « unverified » dans le corpus : à confirmer auprès du service urbanisme."
        )

    return Determination(
        verdict=entry.verdict,  # type: ignore[arg-type]
        verdict_fr=_render_verdict_fr(entry, brief, zoning),
        matched_rule_ids=[entry.id],
        confidence=entry.confidence,
        notes_fr=notes,
    )
