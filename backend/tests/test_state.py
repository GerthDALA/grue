"""M3 — Change Contract : provenance, non-écrasement user, vision sans mesure."""

from __future__ import annotations

import pytest

from grue.errors import ValidationFailed
from grue.state import (
    create_session,
    get_field,
    get_suggestions,
    set_field,
)


def test_sources_are_recorded():
    s = create_session()
    set_field(s, "archetype", "abri", "user")
    set_field(s, "materiaux_projet", "bois", "agent")
    assert get_field(s, "archetype") == {"value": "abri", "source": "user"}
    assert get_field(s, "materiaux_projet")["source"] == "agent"


def test_agent_cannot_overwrite_user_field():
    s = create_session()
    set_field(s, "emprise_m2", 12.0, "user")
    write = set_field(s, "emprise_m2", 15.0, "agent")
    assert write.accepted is False
    # La valeur utilisateur est intacte ; la tentative devient une suggestion.
    assert get_field(s, "emprise_m2") == {"value": 12.0, "source": "user"}
    suggestions = get_suggestions(s)
    assert len(suggestions) == 1
    assert suggestions[0].field == "emprise_m2" and suggestions[0].value == 15.0


def test_user_field_survives_three_agent_turns():
    s = create_session()
    set_field(s, "emprise_m2", 12.0, "user")
    for attempt in (13.0, 14.0, 15.0):
        set_field(s, "emprise_m2", attempt, "agent")
    assert get_field(s, "emprise_m2") == {"value": 12.0, "source": "user"}
    assert len(get_suggestions(s)) == 3


def test_user_can_overwrite_own_field():
    s = create_session()
    set_field(s, "emprise_m2", 12.0, "user")
    write = set_field(s, "emprise_m2", 14.0, "user")
    assert write.accepted
    assert get_field(s, "emprise_m2")["value"] == 14.0


def test_agent_field_can_be_refined_by_agent():
    s = create_session()
    set_field(s, "materiaux_projet", "bois", "agent")
    write = set_field(s, "materiaux_projet", "bois douglas", "agent")
    assert write.accepted


def test_vision_never_measures():
    s = create_session()
    with pytest.raises(ValidationFailed) as exc:
        set_field(s, "emprise_m2", 12.0, "vision")
    assert "vision" in exc.value.error_fr.lower()
    # Les champs non dimensionnels restent autorisés pour la vision.
    write = set_field(s, "materiaux_existants", ["enduit blanc"], "vision")
    assert write.accepted


def test_invalid_source_rejected():
    s = create_session()
    with pytest.raises(ValidationFailed):
        set_field(s, "emprise_m2", 12.0, "hacker")
