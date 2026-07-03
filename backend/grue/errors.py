"""Erreurs applicatives avec messages français destinés au frontend.

Le contrat d'erreur est : {"error_fr": ..., "action_fr": ..., "code": ...}.
Le frontend affiche ces textes tels quels ; le backend ne produit jamais de HTML.
"""

from __future__ import annotations


class GrueError(Exception):
    status_code = 500
    code = "erreur_interne"

    def __init__(self, error_fr: str, action_fr: str = "Réessayez dans un instant.") -> None:
        super().__init__(error_fr)
        self.error_fr = error_fr
        self.action_fr = action_fr

    def payload(self) -> dict:
        return {"code": self.code, "error_fr": self.error_fr, "action_fr": self.action_fr}


class CacheMissOffline(GrueError):
    """DEMO_OFFLINE=1 et la réponse n'est pas dans le cache : on échoue bruyamment."""

    status_code = 503
    code = "cache_manquant_hors_ligne"

    def __init__(self, key_desc: str) -> None:
        super().__init__(
            f"Mode démo hors ligne : la donnée « {key_desc} » n'est pas dans le cache.",
            "Lancez `make preload` avec accès réseau, puis relancez la démo.",
        )


class UpstreamError(GrueError):
    status_code = 502
    code = "service_externe_indisponible"


class NotFoundError(GrueError):
    status_code = 404
    code = "introuvable"


class ValidationFailed(GrueError):
    status_code = 422
    code = "donnees_invalides"


class AgentUnavailable(GrueError):
    status_code = 503
    code = "agent_indisponible"

    def __init__(self) -> None:
        super().__init__(
            "L'assistant IA n'est pas disponible (clé API absente).",
            "Définissez ANTHROPIC_API_KEY, ou GRUE_AGENT_FALLBACK=template pour un mode dégradé assumé.",
        )
