"""Endpoints du contrat §7 (gelé) + ajout documenté PUT /api/fields.

Le backend n'émet jamais de HTML de présentation : valeurs, JSON typé, documents
SVG bruts, PDF. Les erreurs portent {code, error_fr, action_fr}.
"""

from __future__ import annotations

import re

from fastapi import APIRouter, File, Form, Query, Response, UploadFile
from pydantic import BaseModel, Field

from .. import photos as photos_mod
from ..agents import greffier, instructeur
from ..contract import (
    ChatTurn,
    Chip,
    DossierPayload,
    InstructeurVerdict,
    ParcelCard,
    PhotoMeta,
    PlacementResult,
)
from ..db import get_conn
from ..dossier.assemble import assemble_dossier
from ..dossier.pdf import render_packet_pdf
from ..errors import ValidationFailed
from ..geo.tiles import get_tile
from ..placement import PlacementInput, compute_placement
from ..resolve import resolve_address
from ..state import chips_for, create_session, get_suggestions, require_session, set_field

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "grue-backend"}


# --- Session ------------------------------------------------------------------

class SessionOut(BaseModel):
    session_id: str


@router.post("/session", response_model=SessionOut)
def post_session() -> SessionOut:
    return SessionOut(session_id=create_session())


# --- Résolution adresse → parcelle → zone → détermination ----------------------

@router.get("/resolve", response_model=ParcelCard)
def get_resolve(
    address: str = Query(min_length=5, description="Adresse postale française"),
    session: str = Query(min_length=4),
) -> ParcelCard:
    require_session(session)
    return resolve_address(session, address)


# --- Chat (Greffier) ------------------------------------------------------------

class ChatIn(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=4000)


@router.post("/chat", response_model=ChatTurn)
def post_chat(body: ChatIn) -> ChatTurn:
    require_session(body.session_id)
    return greffier.chat_turn(body.session_id, body.message)


# --- Champs (édition utilisateur des chips ; ajout documenté au contrat) --------

class FieldIn(BaseModel):
    session_id: str
    field: str
    value: object


class FieldsOut(BaseModel):
    chips: list[Chip]
    suggestions: list[Chip]


@router.put("/fields", response_model=FieldsOut)
def put_field(body: FieldIn) -> FieldsOut:
    require_session(body.session_id)
    set_field(body.session_id, body.field, body.value, "user")
    return FieldsOut(chips=chips_for(body.session_id), suggestions=get_suggestions(body.session_id))


@router.get("/fields", response_model=FieldsOut)
def get_fields_endpoint(session: str = Query(min_length=4)) -> FieldsOut:
    require_session(session)
    return FieldsOut(chips=chips_for(session), suggestions=get_suggestions(session))


# --- Photos ----------------------------------------------------------------------

@router.post("/photos", response_model=PhotoMeta)
async def post_photo(
    session_id: str = Form(...),
    role: str = Form("dp7"),
    file: UploadFile = File(...),
) -> PhotoMeta:
    require_session(session_id)
    data = await file.read()
    return photos_mod.ingest_photo(session_id, file.filename or "photo.jpg", data, role)


@router.get("/photos/{photo_id}")
def get_photo(photo_id: str) -> Response:
    meta, data = photos_mod.get_photo_bytes(photo_id)
    mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    return Response(content=data, media_type=mime)


class AnnotationIn(BaseModel):
    session_id: str
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    label_fr: str = Field(default="Projet", max_length=80)


@router.put("/photos/{photo_id}/annotation", response_model=PhotoMeta)
def put_annotation(photo_id: str, body: AnnotationIn) -> PhotoMeta:
    require_session(body.session_id)
    return photos_mod.set_annotation(
        body.session_id, photo_id, {"x": body.x, "y": body.y, "label_fr": body.label_fr}
    )


# --- Placement --------------------------------------------------------------------

class PlacementIn(BaseModel):
    session_id: str
    anchor_lat: float
    anchor_lon: float
    rotation_deg: float = 0
    width_m: float
    length_m: float


@router.put("/placement", response_model=PlacementResult)
def put_placement(body: PlacementIn) -> PlacementResult:
    require_session(body.session_id)
    placement = PlacementInput(
        anchor_lat=body.anchor_lat,
        anchor_lon=body.anchor_lon,
        rotation_deg=body.rotation_deg,
        width_m=body.width_m,
        length_m=body.length_m,
    )
    return compute_placement(body.session_id, placement)


# --- Dossier / Instructeur / PDF -----------------------------------------------------

@router.get("/dossier", response_model=DossierPayload)
def get_dossier(session: str = Query(min_length=4)) -> DossierPayload:
    require_session(session)
    return assemble_dossier(session)


@router.post("/instructeur", response_model=InstructeurVerdict)
def post_instructeur(body: SessionOut) -> InstructeurVerdict:
    require_session(body.session_id)
    # Contexte isolé : l'instructeur ne reçoit QUE le dossier assemblé.
    dossier = assemble_dossier(body.session_id)
    return instructeur.review(dossier)


@router.get("/packet.pdf")
def get_packet(session: str = Query(min_length=4), with_review: bool = Query(default=True)) -> Response:
    require_session(session)
    dossier = assemble_dossier(session)
    verdict = instructeur.review(dossier) if with_review else None
    pdf = render_packet_pdf(dossier, verdict)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="grue-dp-{session}.pdf"'},
    )


# --- Liste d'attente ------------------------------------------------------------------

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


class WaitlistIn(BaseModel):
    email: str
    project_type: str = Field(min_length=2, max_length=60)
    commune: str | None = Field(default=None, max_length=120)


class WaitlistOut(BaseModel):
    position: int


@router.post("/waitlist", response_model=WaitlistOut)
def post_waitlist(body: WaitlistIn) -> WaitlistOut:
    email = body.email.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValidationFailed(
            "Adresse e-mail invalide.", "Vérifiez le format de l'adresse (nom@domaine.fr)."
        )
    conn = get_conn()
    existing = conn.execute("SELECT id FROM waitlist WHERE email = ?", (email,)).fetchone()
    if existing is None:
        conn.execute(
            "INSERT INTO waitlist (email, project_type, commune) VALUES (?, ?, ?)",
            (email, body.project_type, body.commune),
        )
        conn.commit()
        row_id = conn.execute("SELECT id FROM waitlist WHERE email = ?", (email,)).fetchone()["id"]
    else:
        row_id = existing["id"]
    # Position réelle : rang d'inscription (comptage, pas un chiffre inventé).
    position = conn.execute(
        "SELECT COUNT(*) AS n FROM waitlist WHERE id <= ?", (row_id,)
    ).fetchone()["n"]
    return WaitlistOut(position=position)


# --- Tuiles -------------------------------------------------------------------------

@router.get("/tiles/{layer}/{z}/{x}/{y}")
def get_tile_endpoint(layer: str, z: int, x: int, y: int) -> Response:
    if not (0 <= z <= 21):
        raise ValidationFailed("Niveau de zoom invalide.", "Utilisez un zoom entre 0 et 21.")
    tile = get_tile(layer, z, x, y)
    return Response(
        content=tile.body,
        media_type=tile.content_type.split(";")[0],
        headers={
            "Cache-Control": "public, max-age=604800",
            "X-Grue-Synthetic": "1" if tile.synthetic else "0",
        },
    )
