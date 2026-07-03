"""Cache disque des réponses HTTP externes — fonctionnalité de premier rang.

Chaque réponse externe (BAN, API Carto, tuiles WMTS) est mise en cache dans SQLite,
indexée par une clé normalisée (URL + paramètres triés). En mode DEMO_OFFLINE=1,
le cache est la seule source : tout miss lève CacheMissOffline (jamais de donnée
fabriquée en silence).

Les entrées `synthetic=1` proviennent d'un jeu d'amorçage explicitement étiqueté
(`make seed-sample`) et sont signalées comme telles dans les réponses.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

import httpx

from .config import get_settings
from .db import get_conn
from .errors import CacheMissOffline, UpstreamError


def cache_key(url: str, params: dict | None = None) -> str:
    normalized = url.rstrip("/") + "?" + json.dumps(
        sorted((params or {}).items()), ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass
class CachedResponse:
    status: int
    content_type: str
    body: bytes
    from_cache: bool
    synthetic: bool

    def json(self):
        return json.loads(self.body.decode("utf-8"))


def put_cache_entry(
    url: str,
    params: dict | None,
    status: int,
    content_type: str,
    body: bytes,
    synthetic: bool = False,
) -> None:
    """Insertion directe (préchargement `make preload` / amorçage étiqueté)."""
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO http_cache (key, url, status, content_type, body, synthetic)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (cache_key(url, params), url, status, content_type, body, int(synthetic)),
    )
    conn.commit()


def get_cache_entry(url: str, params: dict | None = None) -> CachedResponse | None:
    row = get_conn().execute(
        "SELECT status, content_type, body, synthetic FROM http_cache WHERE key = ?",
        (cache_key(url, params),),
    ).fetchone()
    if row is None:
        return None
    return CachedResponse(
        status=row["status"],
        content_type=row["content_type"],
        body=row["body"],
        from_cache=True,
        synthetic=bool(row["synthetic"]),
    )


def cached_get(
    url: str,
    params: dict | None = None,
    *,
    client: httpx.Client | None = None,
    describe: str | None = None,
) -> CachedResponse:
    """GET avec cache disque. Ordre : cache → réseau (sauf DEMO_OFFLINE)."""
    settings = get_settings()
    hit = get_cache_entry(url, params)
    if hit is not None:
        return hit
    if settings.demo_offline:
        raise CacheMissOffline(describe or url)

    own_client = client is None
    http = client or httpx.Client(timeout=settings.request_timeout, follow_redirects=True)
    try:
        try:
            resp = http.get(url, params=params)
        except httpx.HTTPError as exc:
            raise UpstreamError(
                f"Le service externe ne répond pas ({describe or url}).",
                "Vérifiez la connexion réseau, ou utilisez le cache préchargé (make preload).",
            ) from exc
    finally:
        if own_client:
            http.close()

    if resp.status_code >= 500:
        raise UpstreamError(
            f"Le service externe est en erreur ({describe or url}, HTTP {resp.status_code}).",
            "Réessayez dans un instant.",
        )
    entry = CachedResponse(
        status=resp.status_code,
        content_type=resp.headers.get("content-type", "application/octet-stream"),
        body=resp.content,
        from_cache=False,
        synthetic=False,
    )
    # On ne met en cache que les réponses exploitables (2xx) : un 4xx transitoire
    # ne doit pas empoisonner le cache de démo.
    if 200 <= resp.status_code < 300:
        put_cache_entry(url, params, entry.status, entry.content_type, entry.body)
    return entry
