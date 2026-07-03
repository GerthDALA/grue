"""Contrat gelé (§7) — modèles Pydantic, miroir des interfaces TypeScript du frontend.

`contract/schema.json` (généré depuis ces modèles via `make schema`) est l'arbitre :
noms de champs et enums doivent correspondre octet pour octet côté frontend.
Ne pas modifier unilatéralement.
"""

from __future__ import annotations

from typing import Literal, Optional, Union

from pydantic import BaseModel, Field

Source = Literal["user", "agent", "vision", "ban", "apicarto", "gpu"]
ZoneType = Literal["U", "AU", "A", "N", "unknown"]
Archetype = Literal["abri", "piscine", "extension", "cloture", "facade"]
Verdict = Literal["NONE", "DP", "DP_RECOMMANDEE", "PC", "DECLINE"]
ChipValue = Union[str, float, int, bool, None, list[str]]


class Determination(BaseModel):
    verdict: Verdict
    verdict_fr: str
    matched_rule_ids: list[str]
    confidence: Literal["verified", "unverified"]
    notes_fr: list[str] = Field(default_factory=list)


class ParcelCard(BaseModel):
    session_id: str
    address_label: str
    citycode: str
    commune: str
    postcode: str
    lat: float
    lon: float
    parcel_id: str
    section: str
    numero: str
    contenance_m2: int
    parcel_geojson: dict
    zone_code: Optional[str]
    zone_type: ZoneType
    zone_libelle: Optional[str]
    partition: Optional[str]
    is_plu: bool
    protected_area: bool
    determination: Optional[Determination]
    synthetic: bool = False
    field_sources: dict[str, Source] = Field(default_factory=dict)


class Chip(BaseModel):
    field: str
    label_fr: str
    value: ChipValue
    unit: Optional[str] = None
    source: Source
    editable: bool = True


class ChatTurn(BaseModel):
    session_id: str
    reply_fr: str
    chip_updates: list[Chip] = Field(default_factory=list)
    suggestions: list[Chip] = Field(default_factory=list)
    brief_complete: bool = False


class PhotoMeta(BaseModel):
    id: str
    session_id: str
    filename: str
    role: Literal["dp6", "dp7", "dp8", "autre"]
    quality_note_fr: str
    materials: list[str] = Field(default_factory=list)
    width: int
    height: int
    url: str
    annotation: Optional[dict] = None


class PlacementResult(BaseModel):
    session_id: str
    polygon_geojson: dict
    emprise_m2: float
    boundary_distances_m: list[float]
    min_boundary_distance_m: float
    conformity_notes_fr: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)


class PlanPiece(BaseModel):
    code: Literal["DP1", "DP2", "DP3", "DP4", "DP5", "DP6", "DP7", "DP8"]
    title_fr: str
    status: Literal["pret", "bientot", "manquant"]
    svg: Optional[str] = None
    generated_at: Optional[str] = None


class CerfaField(BaseModel):
    cerfa_ref: str
    label_fr: str
    value: ChipValue
    computed: bool = False


class ComputedValues(BaseModel):
    """Toutes les valeurs numériques du dossier — calculées en Python (règle 3)."""

    emprise_projet_m2: Optional[float] = None
    surface_plancher_creee_m2: Optional[float] = None
    surface_existante_m2: Optional[float] = None
    surface_totale_apres_m2: Optional[float] = None
    boundary_distances_m: list[float] = Field(default_factory=list)
    min_boundary_distance_m: Optional[float] = None


class CoherenceDiff(BaseModel):
    field: str
    cerfa_value: ChipValue
    plan_value: ChipValue
    delta: Optional[float] = None
    message_fr: str


class DossierPayload(BaseModel):
    session_id: str
    generated_at: str
    parcel: ParcelCard
    brief: dict[str, ChipValue]
    field_sources: dict[str, Source]
    archetype: Optional[Archetype]
    determination: Optional[Determination]
    cerfa: list[CerfaField]
    notice_fr: str
    notice_source: Literal["agent", "template"]
    pieces: list[PlanPiece]
    photos: list[PhotoMeta]
    computed: ComputedValues
    coherence: list[CoherenceDiff] = Field(default_factory=list)


class InstructeurIssue(BaseModel):
    id: str
    severity: Literal["bloquant", "majeur", "mineur"]
    piece: Optional[str] = None
    message_fr: str
    suggestion_fr: Optional[str] = None


class InstructeurVerdict(BaseModel):
    session_id: str
    score: int = Field(ge=0, le=100)
    decision: Literal["favorable", "favorable_avec_reserves", "incomplet"]
    issues: list[InstructeurIssue] = Field(default_factory=list)
    letter_fr: str
    checked_at: str
    generated_by: Literal["agent", "precheck"]


CONTRACT_MODELS = [
    ParcelCard,
    Determination,
    Chip,
    ChatTurn,
    PhotoMeta,
    PlacementResult,
    PlanPiece,
    CerfaField,
    ComputedValues,
    CoherenceDiff,
    DossierPayload,
    InstructeurIssue,
    InstructeurVerdict,
]
