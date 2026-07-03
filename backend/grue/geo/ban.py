"""Géocodage : Base Adresse Nationale (BAN).

GET https://api-adresse.data.gouv.fr/search/?q={adresse}&limit=1
→ coordonnées, code INSEE (citycode), libellé.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..cache import cached_get
from ..config import get_settings
from ..errors import NotFoundError, UpstreamError


@dataclass
class BanResult:
    label: str
    citycode: str
    city: str
    postcode: str
    lon: float
    lat: float
    synthetic: bool


def geocode(address: str) -> BanResult:
    settings = get_settings()
    resp = cached_get(
        settings.ban_url,
        {"q": address, "limit": 1},
        describe=f"géocodage BAN « {address} »",
    )
    if resp.status >= 400:
        raise UpstreamError(
            f"Le géocodeur BAN a répondu HTTP {resp.status}.",
            "Vérifiez l'adresse saisie puis réessayez.",
        )
    data = resp.json()
    features = data.get("features") or []
    if not features:
        raise NotFoundError(
            f"Adresse introuvable : « {address} ».",
            "Précisez le numéro, la voie et le code postal (ex. « 10 rue de la Gare 22300 Lannion »).",
        )
    feat = features[0]
    props = feat.get("properties", {})
    lon, lat = feat["geometry"]["coordinates"][:2]
    return BanResult(
        label=props.get("label", address),
        citycode=props.get("citycode", ""),
        city=props.get("city", ""),
        postcode=props.get("postcode", ""),
        lon=float(lon),
        lat=float(lat),
        synthetic=resp.synthetic,
    )
