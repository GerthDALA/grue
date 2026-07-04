"""Enveloppe Anthropic SDK commune aux trois agents.

- Sorties strictement JSON (structured outputs `output_config.format`).
- Tout nombre produit par un LLM est un INPUT NON FIABLE : les appelants
  recalculent ou valident en Python (règle §2.3 du brief).
- Sans clé API : AgentUnavailable (jamais de simulation silencieuse).
"""

from __future__ import annotations

import json
from typing import Any

from ..config import get_settings
from ..errors import AgentUnavailable, UpstreamError


def complete_structured(
    *,
    system: str,
    messages: list[dict],
    schema: dict,
    temperature: float | None = None,
    max_tokens: int = 2048,
) -> dict[str, Any]:
    """Un appel Messages → dict validé JSON. Lève AgentUnavailable sans clé."""
    settings = get_settings()
    if not settings.agents_enabled:
        raise AgentUnavailable()

    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    kwargs: dict[str, Any] = {
        "model": settings.agent_model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": messages,
        "output_config": {"format": {"type": "json_schema", "schema": schema}},
    }
    if temperature is not None:
        kwargs["temperature"] = temperature
    try:
        response = client.messages.create(**kwargs)
    except anthropic.APIError as exc:
        raise UpstreamError(
            "L'assistant IA a rencontré une erreur technique.",
            "Réessayez dans un instant.",
        ) from exc

    if response.stop_reason == "refusal":
        raise UpstreamError(
            "L'assistant IA a refusé de traiter cette demande.",
            "Reformulez votre message.",
        )
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise UpstreamError(
            "L'assistant IA a produit une réponse illisible.",
            "Réessayez dans un instant.",
        ) from exc
