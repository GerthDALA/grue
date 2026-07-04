"""M3 — Greffier : conversation scriptée (LLM simulé), chips, Change Contract."""

from __future__ import annotations

import pytest

from grue.agents import greffier
from grue.state import create_session, get_field, get_fields, set_field


class ScriptedLLM:
    """Remplace client.complete_structured par un script de réponses."""

    def __init__(self, turns: list[dict]):
        self.turns = list(turns)
        self.calls: list[dict] = []

    def __call__(self, *, system: str, messages: list[dict], schema: dict, **kwargs) -> dict:
        self.calls.append({"system": system, "messages": messages, "schema": schema})
        return self.turns.pop(0)


@pytest.fixture
def scripted(monkeypatch):
    def install(turns: list[dict]) -> ScriptedLLM:
        llm = ScriptedLLM(turns)
        monkeypatch.setattr(greffier.client, "complete_structured", llm)
        return llm

    return install


def test_scripted_conversation_yields_complete_abri_brief(scripted):
    llm = scripted(
        [
            {
                "reply_fr": "Très bien ! Quelle sera l'emprise au sol de votre abri, "
                "car elle détermine le seuil applicable (abri_dp_5_20) ?",
                "chip_updates": [{"field": "archetype", "value": "abri"}],
                "brief_complete": False,
            },
            {
                "reply_fr": "Parfait, 12 m² : votre projet relève de la déclaration préalable.",
                "chip_updates": [{"field": "emprise_m2", "value": 12}],
                "brief_complete": True,
            },
        ]
    )
    s = create_session()
    t1 = greffier.chat_turn(s, "Bonjour, je veux construire un abri de jardin.")
    assert t1.brief_complete is False
    assert [c.field for c in t1.chip_updates] == ["archetype"]

    t2 = greffier.chat_turn(s, "Il fera 12 m².")
    assert t2.brief_complete is True
    assert get_fields(s)["emprise_m2"] == {"value": 12.0, "source": "agent"}

    # Le prompt système injecte l'extrait de corpus (jamais la loi « de mémoire »)
    # et l'état courant du projet.
    assert "[corpus v" in llm.calls[0]["system"]
    assert "abri_dp_5_20" in llm.calls[1]["system"]
    assert "archetype = 'abri'" in llm.calls[1]["system"]
    # L'historique de conversation est rejoué au second tour.
    assert llm.calls[1]["messages"][0]["content"].startswith("Bonjour")


def test_user_field_survives_three_greffier_turns(scripted):
    s = create_session()
    set_field(s, "archetype", "abri", "user")
    set_field(s, "emprise_m2", 12.0, "user")

    turns = [
        {
            "reply_fr": f"Tour {i} : je crois que la surface est plutôt {13 + i} m².",
            "chip_updates": [{"field": "emprise_m2", "value": 13 + i}],
            "brief_complete": True,
        }
        for i in range(3)
    ]
    scripted(turns)
    last = None
    for i in range(3):
        last = greffier.chat_turn(s, f"message {i}")
    # La valeur utilisateur est intacte après trois tours d'agent.
    assert get_field(s, "emprise_m2") == {"value": 12.0, "source": "user"}
    # Les tentatives sont exposées comme suggestions, jamais appliquées.
    assert len(last.suggestions) == 3
    assert all(c.field == "emprise_m2" for c in last.suggestions)
    assert all(c.value in (13.0, 14.0, 15.0) for c in last.suggestions)


def test_llm_garbage_is_never_stored(scripted):
    scripted(
        [
            {
                "reply_fr": "OK",
                "chip_updates": [
                    {"field": "emprise_m2", "value": "douze"},        # non numérique
                    {"field": "emprise_m2", "value": -4},              # hors plage
                    {"field": "champ_inconnu", "value": 1},            # hors contrat
                    {"field": "archetype", "value": "gratte-ciel"},    # archétype inconnu
                    {"field": "hauteur_m", "value": "2,40 m²"},        # coercition FR
                ],
                "brief_complete": False,
            }
        ]
    )
    s = create_session()
    turn = greffier.chat_turn(s, "test")
    fields = get_fields(s)
    assert "emprise_m2" not in fields
    assert "champ_inconnu" not in fields
    assert "archetype" not in fields
    assert fields["hauteur_m"]["value"] == 2.4
    assert [c.field for c in turn.chip_updates] == ["hauteur_m"]


def test_brief_complete_is_recomputed_in_python(scripted):
    # Le LLM prétend que le brief est complet alors que l'emprise manque :
    # la décision est recalculée côté Python.
    scripted(
        [
            {
                "reply_fr": "Tout est bon !",
                "chip_updates": [{"field": "archetype", "value": "abri"}],
                "brief_complete": True,
            }
        ]
    )
    s = create_session()
    turn = greffier.chat_turn(s, "abri")
    assert turn.brief_complete is False
