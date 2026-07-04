"""M7 — Instructeur Simulé : isolation structurelle, précontrôles, défaut semé.

Les tests de cohérence 3× avec le LLM réel sont marqués `live` (exigent
ANTHROPIC_API_KEY) ; la partie déterministe (précontrôles) est testée partout.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path

import pytest

from grue.agents import instructeur
from grue.dossier.assemble import assemble_dossier
from tests.conftest import live
from tests.test_dossier import make_session

FORBIDDEN_IMPORTS = {"grue.state", "grue.db", "grue.agents.greffier", "grue.photos", "grue.placement"}


def test_structural_isolation_no_access_to_chat_or_state():
    """Gate §2.5 : le module instructeur n'importe ni l'état, ni la base,
    ni le stockage de conversation — l'isolation est structurelle."""
    source = Path(instructeur.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            level_prefix = "grue." if node.level else ""
            imported.add(level_prefix + module)
            imported |= {f"{level_prefix}{module}.{a.name}" for a in node.names}
    hits = {imp for imp in imported for bad in FORBIDDEN_IMPORTS if imp.startswith(bad)}
    assert not hits, f"imports interdits dans l'instructeur : {hits}"
    assert "chat" not in source.replace("historique", "")


@pytest.mark.usefixtures("seeded", "offline")
def test_precheck_clean_dossier_scores_high(monkeypatch):
    s = make_session(monkeypatch)
    verdict = instructeur.review(assemble_dossier(s))
    assert verdict.generated_by == "precheck"
    assert verdict.score >= 85
    assert verdict.decision == "favorable"
    assert not [i for i in verdict.issues if i.severity in {"bloquant", "majeur"}]
    assert "Madame, Monsieur" in verdict.letter_fr


@pytest.mark.usefixtures("seeded", "offline")
def test_precheck_catches_seeded_mismatch_3_of_3(monkeypatch):
    # Défaut semé (CERFA 12 m² / plan 15 m²) : détecté à chacune des 3 passes.
    s = make_session(monkeypatch, declared=12.0, drawn=(5.0, 3.0))
    dossier = assemble_dossier(s)
    for _ in range(3):
        verdict = instructeur.review(dossier)
        mismatch_issues = [i for i in verdict.issues if "Incohérence" in i.message_fr]
        assert len(mismatch_issues) == 1
        assert mismatch_issues[0].severity == "majeur"
        assert verdict.decision == "favorable_avec_reserves"
        assert verdict.score < 95


@pytest.mark.usefixtures("seeded", "offline")
def test_missing_photos_lower_score(monkeypatch):
    s = make_session(monkeypatch, with_photos=False)
    verdict = instructeur.review(assemble_dossier(s))
    assert {i.piece for i in verdict.issues} >= {"DP6", "DP7", "DP8"}
    assert verdict.decision == "favorable_avec_reserves"


@pytest.mark.usefixtures("seeded", "offline")
def test_agent_verdict_cannot_hide_precomputed_diffs(monkeypatch):
    """Même si le LLM « oublie » l'écart pré-calculé, il est réinjecté d'office."""
    s = make_session(monkeypatch, declared=12.0, drawn=(5.0, 3.0))
    dossier = assemble_dossier(s)
    monkeypatch.setattr(
        instructeur.client,
        "complete_structured",
        lambda **kw: {
            "score": 100,
            "decision": "favorable",
            "issues": [],
            "letter_fr": "Tout est parfait.",
        },
    )
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-fake")
    verdict = instructeur.review(dossier)
    assert verdict.generated_by == "agent"
    assert any("Incohérence" in i.message_fr for i in verdict.issues)
    assert verdict.decision == "favorable_avec_reserves"  # jamais plus favorable que les contrôles
    assert verdict.score < 100


# --- Tests LIVE (LLM réel ; brief M7 : 3× ≥ 85 et zéro invention ; défaut 3/3) ---

@live
@pytest.mark.live
@pytest.mark.usefixtures("seeded")
def test_live_clean_dossier_3_runs(monkeypatch):
    s = make_session(monkeypatch)
    dossier = assemble_dossier(s)
    for run in range(3):
        verdict = instructeur.review(dossier)
        assert verdict.score >= 85, f"passe {run + 1} : score {verdict.score} < 85"
        assert not [i for i in verdict.issues if i.severity == "bloquant"], (
            f"passe {run + 1} : problème fabriqué {verdict.issues}"
        )


@live
@pytest.mark.live
@pytest.mark.usefixtures("seeded")
def test_live_seeded_mismatch_caught_3_of_3(monkeypatch):
    s = make_session(monkeypatch, declared=12.0, drawn=(5.0, 3.0))
    dossier = assemble_dossier(s)
    for run in range(3):
        verdict = instructeur.review(dossier)
        assert any(
            "12" in i.message_fr and "15" in i.message_fr for i in verdict.issues
        ), f"passe {run + 1} : écart CERFA/plan non signalé"
