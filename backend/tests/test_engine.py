"""M2 — moteur de règles : toutes les bornes (5, 10, 20, 40, 100, 150, ±0,1).

Chaque cas vérifie le verdict ET l'id de règle du corpus qui l'a produit.
"""

from __future__ import annotations

import pytest

from grue.rules.corpus import load_corpus
from grue.rules.engine import RulesBrief, RulesZoning, determine

ZONE_U_PLU = RulesZoning(zone_type="U", zone_code="UC", is_plu=True)
ZONE_A = RulesZoning(zone_type="A", zone_code="A", is_plu=True)
ZONE_RNU = RulesZoning(zone_type="unknown", is_plu=False)
ZONE_PROTEGEE = RulesZoning(zone_type="U", zone_code="UA", is_plu=True, protected=True)


def abri(emprise):
    return RulesBrief(archetype="abri", emprise_m2=emprise)


def piscine(bassin, haute=False):
    return RulesBrief(archetype="piscine", bassin_m2=bassin, couverture_haute=haute)


def extension(creee, existante=100.0):
    return RulesBrief(
        archetype="extension", surface_creee_m2=creee, surface_existante_m2=existante
    )


# --- Abri : bornes 5 et 20 -------------------------------------------------

@pytest.mark.parametrize(
    "emprise,verdict,rule_id",
    [
        (4.9, "NONE", "abri_none_5"),
        (5.0, "NONE", "abri_none_5"),
        (5.1, "DP", "abri_dp_5_20"),
        (12.0, "DP", "abri_dp_5_20"),
        (19.9, "DP", "abri_dp_5_20"),
        (20.0, "DP", "abri_dp_5_20"),
        (20.1, "PC", "abri_pc_20"),
    ],
)
def test_abri_boundaries(emprise, verdict, rule_id):
    det = determine(abri(emprise), ZONE_U_PLU)
    assert det.verdict == verdict
    assert det.matched_rule_ids == [rule_id]


# --- Piscine : bornes 10 et 100, couverture 1,80 m ---------------------------

@pytest.mark.parametrize(
    "bassin,haute,verdict,rule_id",
    [
        (9.9, False, "NONE", "piscine_none_10"),
        (10.0, False, "NONE", "piscine_none_10"),
        (10.1, False, "DP", "piscine_dp_10_100"),
        (99.9, False, "DP", "piscine_dp_10_100"),
        (100.0, False, "DP", "piscine_dp_10_100"),
        (100.1, False, "PC", "piscine_pc_100"),
        (50.0, True, "PC", "piscine_pc_couverture"),
    ],
)
def test_piscine_boundaries(bassin, haute, verdict, rule_id):
    det = determine(piscine(bassin, haute), ZONE_U_PLU)
    assert det.verdict == verdict
    assert det.matched_rule_ids == [rule_id]


# --- Extension : bornes 5, 20, 40, 150 ; dépendance zone U/PLU ---------------

@pytest.mark.parametrize(
    "creee,existante,zone,verdict,rule_id",
    [
        (4.9, 100, ZONE_U_PLU, "NONE", "extension_none_5"),
        (5.0, 100, ZONE_U_PLU, "NONE", "extension_none_5"),
        (5.1, 100, ZONE_U_PLU, "DP", "extension_dp_5_20"),
        (20.0, 100, ZONE_U_PLU, "DP", "extension_dp_5_20"),
        (20.1, 100, ZONE_U_PLU, "DP", "extension_dp_20_40_zone_u"),
        (40.0, 100, ZONE_U_PLU, "DP", "extension_dp_20_40_zone_u"),
        (40.1, 100, ZONE_U_PLU, "PC", "extension_pc_40"),
        # Hors zone U d'un PLU, le seuil dérogatoire 40 m² ne s'applique pas.
        (20.1, 100, ZONE_A, "PC", "extension_pc_20_40_hors_zone_u"),
        (40.0, 100, ZONE_RNU, "PC", "extension_pc_20_40_hors_zone_u"),
        # Total après travaux exactement 150 m² : encore DP (borne incluse).
        (30.0, 120.0, ZONE_U_PLU, "DP", "extension_dp_20_40_zone_u"),
    ],
)
def test_extension_boundaries(creee, existante, zone, verdict, rule_id):
    det = determine(extension(creee, existante), zone)
    assert det.verdict == verdict
    assert det.matched_rule_ids == [rule_id]


def test_extension_total_over_150_declines_for_architect():
    # 30 m² créés + 120,1 m² existants = 150,1 m² → DECLINE (architecte obligatoire).
    det = determine(extension(30.0, 120.1), ZONE_U_PLU)
    assert det.verdict == "DECLINE"
    assert det.matched_rule_ids == ["override_architecte_150"]
    assert "architecte" in det.verdict_fr


# --- Overrides secteur protégé ------------------------------------------------

def test_protected_zone_declines_even_tiny_abri():
    det = determine(abri(4.0), ZONE_PROTEGEE)
    assert det.verdict == "DECLINE"
    assert det.matched_rule_ids == ["override_protected"]
    assert "Bâtiments de France" in det.verdict_fr


def test_near_monument_flag_declines():
    brief = RulesBrief(archetype="piscine", bassin_m2=20.0, near_monument_500m=True)
    det = determine(brief, ZONE_U_PLU)
    assert det.verdict == "DECLINE"
    assert det.matched_rule_ids == ["override_protected"]


# --- Clôture / façade ----------------------------------------------------------

def test_cloture_encodes_uncertainty_honestly():
    det = determine(RulesBrief(archetype="cloture"), ZONE_U_PLU)
    assert det.verdict == "DP_RECOMMANDEE"
    assert det.confidence == "unverified"
    assert "délibération" in det.verdict_fr


def test_facade_is_dp():
    det = determine(RulesBrief(archetype="facade"), ZONE_U_PLU)
    assert det.verdict == "DP"
    assert det.matched_rule_ids == ["facade_dp"]


# --- Comportements du moteur ---------------------------------------------------

def test_missing_metric_returns_incomplete_not_guess():
    det = determine(RulesBrief(archetype="abri"), ZONE_U_PLU)
    assert det.verdict == "DP_RECOMMANDEE"
    assert "manque" in det.verdict_fr


def test_verdict_fr_is_assembled_from_corpus_templates():
    det = determine(abri(12.0), ZONE_U_PLU)
    assert "12" in det.verdict_fr and "R*421-9" in det.verdict_fr


def test_rnu_zone_adds_note():
    det = determine(abri(12.0), ZONE_RNU)
    assert det.verdict == "DP"
    assert any("RNU" in n or "Zonage" in n for n in det.notes_fr)


def test_every_corpus_entry_has_source_and_confidence():
    corpus = load_corpus()
    assert len(corpus.entries) >= 15
    for entry in corpus.entries:
        assert entry.sources, f"{entry.id} sans source"
        assert all(s.startswith("https://") for s in entry.sources)
        assert entry.confidence in {"verified", "unverified"}
        assert entry.article
