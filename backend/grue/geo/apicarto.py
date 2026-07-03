"""IGN API Carto : cadastre (parcelle) et GPU (zonage d'urbanisme).

- /cadastre/parcelle?geom={point geojson} → polygone de parcelle, section, numéro, contenance
- /gpu/zone-urba?geom={point geojson}     → type de zone (U/AU/A/N), libellé, partition

La partition GPU (ex. « DU_22113 ») indique un document d'urbanisme communal ;
le typezone détermine le seuil 20/40 m² des extensions.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..cache import cached_get
from ..config import get_settings
from ..errors import NotFoundError, UpstreamError

# Mots-clés (minuscules, sans accents normalisés au plus simple) signalant un
# secteur protégé dans les libellés GPU — déclenchent l'orientation ABF (DECLINE).
PROTECTED_KEYWORDS = [
    "monument",
    "abords",
    "site patrimonial",
    "secteur sauvegarde",
    "secteur sauvegardé",
    "avap",
    "zppaup",
    "classe au titre des monuments",
    "site classe",
    "site classé",
    "site inscrit",
]


def _point_geom(lon: float, lat: float) -> str:
    return json.dumps(
        {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]},
        separators=(",", ":"),
    )


@dataclass
class ParcelResult:
    parcel_id: str
    section: str
    numero: str
    contenance_m2: int
    geometry_geojson: dict
    synthetic: bool


@dataclass
class ZoneResult:
    zone_code: str | None
    zone_type: str  # U | AU | A | N | unknown
    libelle: str | None
    partition: str | None
    is_plu: bool
    protected: bool
    synthetic: bool
    raw_libelles: list[str] = field(default_factory=list)


def fetch_parcel(lon: float, lat: float) -> ParcelResult:
    settings = get_settings()
    url = f"{settings.apicarto_url}/cadastre/parcelle"
    resp = cached_get(
        url,
        {"geom": _point_geom(lon, lat)},
        describe=f"parcelle cadastrale au point ({lat:.5f}, {lon:.5f})",
    )
    if resp.status >= 400:
        raise UpstreamError(
            f"API Carto cadastre a répondu HTTP {resp.status}.",
            "Réessayez ; si l'erreur persiste, vérifiez le point interrogé.",
        )
    features = resp.json().get("features") or []
    if not features:
        raise NotFoundError(
            "Aucune parcelle cadastrale trouvée à cette adresse.",
            "Vérifiez l'adresse ou cliquez directement sur la parcelle dans la carte.",
        )
    feat = features[0]
    props = feat.get("properties", {})
    idu = props.get("idu") or ""
    if not idu:
        code_dep = props.get("code_dep", "")
        code_com = props.get("code_com", "")
        com_abs = props.get("com_abs", "000")
        section = props.get("section", "")
        numero = props.get("numero", "")
        idu = f"{code_dep}{code_com}{com_abs}{section:0>2}{numero:0>4}"
    return ParcelResult(
        parcel_id=idu,
        section=props.get("section", ""),
        numero=str(props.get("numero", "")),
        contenance_m2=int(props.get("contenance") or 0),
        geometry_geojson=feat["geometry"],
        synthetic=resp.synthetic,
    )


def fetch_zone(lon: float, lat: float) -> ZoneResult:
    settings = get_settings()
    url = f"{settings.apicarto_url}/gpu/zone-urba"
    resp = cached_get(
        url,
        {"geom": _point_geom(lon, lat)},
        describe=f"zonage GPU au point ({lat:.5f}, {lon:.5f})",
    )
    if resp.status >= 400:
        raise UpstreamError(
            f"API Carto GPU a répondu HTTP {resp.status}.",
            "Réessayez dans un instant.",
        )
    features = resp.json().get("features") or []
    if not features:
        # Commune au RNU (pas de document d'urbanisme numérisé) : zonage inconnu.
        return ZoneResult(
            zone_code=None,
            zone_type="unknown",
            libelle=None,
            partition=None,
            is_plu=False,
            protected=False,
            synthetic=resp.synthetic,
        )
    props = features[0].get("properties", {})
    libelles = [f.get("properties", {}).get("libelong") or "" for f in features]
    libelles += [f.get("properties", {}).get("libelle") or "" for f in features]
    typezone = (props.get("typezone") or "").strip()
    zone_type = typezone if typezone in {"U", "AU", "A", "N"} else "unknown"
    combined = " ".join(libelles).lower()
    protected = any(kw in combined for kw in PROTECTED_KEYWORDS)
    partition = props.get("partition")
    # Une partition GPU « DU_xxxxx » désigne un document d'urbanisme (PLU/PLUi/POS).
    is_plu = bool(partition and str(partition).upper().startswith("DU_"))
    return ZoneResult(
        zone_code=props.get("libelle"),
        zone_type=zone_type,
        libelle=props.get("libelong") or props.get("libelle"),
        partition=partition,
        is_plu=is_plu,
        protected=protected,
        synthetic=resp.synthetic,
        raw_libelles=[l for l in libelles if l],
    )
