"""Instructeur Simulé — contexte ISOLÉ (règle §2.5 du brief).

Ce module ne touche ni au stockage de conversation, ni à l'état projet, ni à la
base : il reçoit UNIQUEMENT le dossier assemblé (JSON), l'extrait de corpus et
la grille de relecture, dans un appel API neuf sans historique. L'isolation est
structurelle : aucun import de grue.state / grue.db / greffier ici (testé).

Le backend pré-calcule les écarts de cohérence (dossier.coherence) : l'agent
confirme et articule, il ne fait pas d'arithmétique. Un écart pré-calculé absent
de la réponse de l'agent est réinjecté d'office dans le verdict.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from ..config import get_settings
from ..contract import DossierPayload, InstructeurIssue, InstructeurVerdict
from ..errors import AgentUnavailable
from ..rules.corpus import load_corpus
from . import client

RUBRIC_FR = """Grille de relecture (service instruction) :
1. Complétude des pièces : DP1 et DP2 présents et lisibles ; photographies DP6-DP8 jointes.
2. Cohérence interne : le CERFA, les paramètres du plan de masse et la notice
   racontent le même projet (surfaces, dimensions, matériaux). Les écarts
   pré-calculés par le système sont fournis : confirmez-les et articulez-les,
   n'en inventez pas d'autres et ne refaites pas les calculs.
3. Conformité au corpus : le régime déclaré (déclaration préalable) correspond
   aux seuils de l'extrait de corpus fourni.
Notation : score 0-100. bloquant = empêche l'instruction ; majeur = demande de
pièces/rectification probable ; mineur = remarque de forme."""

_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "minimum": 0, "maximum": 100},
        "decision": {
            "type": "string",
            "enum": ["favorable", "favorable_avec_reserves", "incomplet"],
        },
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["bloquant", "majeur", "mineur"]},
                    "piece": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                    "message_fr": {"type": "string"},
                    "suggestion_fr": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                },
                "required": ["severity", "piece", "message_fr", "suggestion_fr"],
                "additionalProperties": False,
            },
        },
        "letter_fr": {"type": "string"},
    },
    "required": ["score", "decision", "issues", "letter_fr"],
    "additionalProperties": False,
}

_SYSTEM = """Tu es un instructeur du service urbanisme d'une mairie française :
expérimenté, courtois, exigeant. Tu relis un dossier de déclaration préalable.

Tu reçois : (1) le dossier assemblé en JSON, (2) un extrait du corpus de règles
(seule source juridique autorisée — cite les ids), (3) la grille de relecture,
(4) les écarts de cohérence pré-calculés par le système.

Règles impératives :
- Ne refais AUCUN calcul : confirme et articule les écarts pré-calculés fournis.
- Ne signale jamais un problème que le dossier ne contient pas (zéro invention).
- letter_fr : courrier de mairie réaliste (en-tête d'objet, formule de politesse),
  reprenant tes observations principales.
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def precheck(dossier: DossierPayload) -> list[InstructeurIssue]:
    """Contrôles déterministes — la vérité terrain que l'agent doit retrouver."""
    issues: list[InstructeurIssue] = []
    seq = 0

    def add(severity: str, piece: str | None, message: str, suggestion: str | None = None):
        nonlocal seq
        seq += 1
        issues.append(
            InstructeurIssue(
                id=f"chk-{seq:02d}",
                severity=severity,  # type: ignore[arg-type]
                piece=piece,
                message_fr=message,
                suggestion_fr=suggestion,
            )
        )

    status = {p.code: p.status for p in dossier.pieces}
    if status.get("DP1") != "pret":
        add("bloquant", "DP1", "Le plan de situation (DP1) est absent du dossier.",
            "Générez le plan de situation avant dépôt.")
    if status.get("DP2") != "pret":
        add("bloquant", "DP2", "Le plan de masse (DP2) est absent du dossier.",
            "Placez le projet sur la parcelle pour générer le plan de masse.")
    for code, label in (("DP6", "document d'insertion"), ("DP7", "photographie proche"), ("DP8", "photographie lointaine")):
        if status.get(code) != "pret":
            add("majeur", code, f"La pièce {code} ({label}) est manquante.",
                "Ajoutez la photographie correspondante.")

    for diff in dossier.coherence:
        add("majeur", "DP2", diff.message_fr,
            "Corrigez la surface déclarée ou replacez le projet sur le plan.")

    det = dossier.determination
    if det is None:
        add("bloquant", None, "Le régime d'autorisation n'a pas pu être déterminé (brief incomplet).",
            "Complétez les caractéristiques du projet.")
    elif det.verdict in {"PC", "DECLINE"}:
        add("bloquant", None,
            f"Le projet ne relève pas d'une déclaration préalable ({det.verdict}) : {det.verdict_fr}",
            "Réorientez le dossier (permis de construire ou consultation préalable).")
    elif det.verdict == "NONE":
        add("mineur", None,
            "Le projet est dispensé de formalité d'après le corpus : le dépôt d'une DP n'est pas nécessaire.",
            None)

    if not dossier.notice_fr.strip():
        add("majeur", "notice", "La notice descriptive est vide.", "Rédigez la notice avant dépôt.")
    return issues


def score_from_issues(issues: list[InstructeurIssue]) -> tuple[int, str]:
    penalty = {"bloquant": 30, "majeur": 12, "mineur": 3}
    score = max(0, 100 - sum(penalty[i.severity] for i in issues))
    if any(i.severity == "bloquant" for i in issues):
        decision = "incomplet"
    elif any(i.severity == "majeur" for i in issues):
        decision = "favorable_avec_reserves"
    else:
        decision = "favorable"
    return score, decision


def _template_letter(dossier: DossierPayload, issues: list[InstructeurIssue], decision: str) -> str:
    intro = {
        "favorable": "votre dossier apparaît complet et cohérent en l'état de la présente pré-instruction.",
        "favorable_avec_reserves": "votre dossier appelle les observations suivantes avant dépôt.",
        "incomplet": "votre dossier ne peut pas être instruit en l'état.",
    }[decision]
    lines = [
        "Objet : pré-instruction de votre déclaration préalable de travaux",
        "",
        "Madame, Monsieur,",
        "",
        f"Après examen des pièces relatives au terrain sis {dossier.parcel.address_label}, {intro}",
    ]
    if issues:
        lines.append("")
        for issue in issues:
            piece = f" (pièce {issue.piece})" if issue.piece else ""
            lines.append(f"— [{issue.severity}]{piece} {issue.message_fr}")
    lines += [
        "",
        "La présente relecture est une simulation d'instruction et ne préjuge pas de la décision de l'autorité compétente.",
        "",
        "Veuillez agréer, Madame, Monsieur, l'expression de ma considération distinguée.",
        "",
        "L'instructeur simulé — service urbanisme (démo Grue)",
    ]
    return "\n".join(lines)


def review(dossier: DossierPayload) -> InstructeurVerdict:
    """Relecture isolée : appel API neuf, dossier JSON + corpus + grille, zéro historique."""
    pre_issues = precheck(dossier)
    corpus_extract = load_corpus().extract_for(dossier.archetype)

    try:
        payload = dossier.model_dump(mode="json")
        # Les SVG sont volumineux et sans intérêt pour la relecture textuelle :
        # remplacés par leur statut (l'agent contrôle la présence, pas le dessin).
        for piece in payload["pieces"]:
            if piece.get("svg"):
                piece["svg"] = f"<présent — {len(piece['svg'])} caractères>"
        user_content = (
            "DOSSIER ASSEMBLÉ (JSON) :\n"
            + json.dumps(payload, ensure_ascii=False)
            + "\n\nEXTRAIT DU CORPUS :\n"
            + corpus_extract
            + "\n\nGRILLE DE RELECTURE :\n"
            + RUBRIC_FR
            + "\n\nÉCARTS PRÉ-CALCULÉS PAR LE SYSTÈME (à confirmer, pas à recalculer) :\n"
            + json.dumps([i.model_dump() for i in pre_issues], ensure_ascii=False)
        )
        raw = client.complete_structured(
            system=_SYSTEM,
            messages=[{"role": "user", "content": user_content}],
            schema=_SCHEMA,
            temperature=0,
            max_tokens=3000,
        )
        issues = []
        for idx, item in enumerate(raw.get("issues", []), start=1):
            issues.append(
                InstructeurIssue(
                    id=f"ins-{idx:02d}",
                    severity=item["severity"],
                    piece=item.get("piece"),
                    message_fr=str(item["message_fr"]),
                    suggestion_fr=item.get("suggestion_fr"),
                )
            )
        # Garde-fou déterministe : un écart pré-calculé oublié par l'agent est réinjecté.
        for pre in pre_issues:
            covered = any(
                pre.piece == i.piece and pre.severity == i.severity for i in issues
            ) or any(pre.message_fr[:40] in i.message_fr for i in issues)
            if not covered:
                issues.append(pre)
        score, decision_floor = score_from_issues(issues)
        decision = raw.get("decision", decision_floor)
        # La décision ne peut pas être plus favorable que ce que les contrôles imposent.
        order = {"incomplet": 0, "favorable_avec_reserves": 1, "favorable": 2}
        if order[decision] > order[decision_floor]:
            decision = decision_floor
        return InstructeurVerdict(
            session_id=dossier.session_id,
            score=min(int(raw.get("score", score)), score) if issues else int(raw.get("score", score)),
            decision=decision,  # type: ignore[arg-type]
            issues=issues,
            letter_fr=str(raw.get("letter_fr", "")).strip() or _template_letter(dossier, issues, decision),
            checked_at=_now_iso(),
            generated_by="agent",
        )
    except AgentUnavailable:
        if get_settings().agent_fallback != "template":
            raise
        score, decision = score_from_issues(pre_issues)
        return InstructeurVerdict(
            session_id=dossier.session_id,
            score=score,
            decision=decision,  # type: ignore[arg-type]
            issues=pre_issues,
            letter_fr=_template_letter(dossier, pre_issues, decision),
            checked_at=_now_iso(),
            generated_by="precheck",
        )
