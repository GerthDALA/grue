"""Réception des photos (rôles typés DP6/DP7/DP8) + notes qualité + matériaux."""

from __future__ import annotations

import io
import json
import uuid

from PIL import Image

from .agents import vision
from .contract import PhotoMeta
from .db import get_conn
from .errors import NotFoundError, ValidationFailed
from .state import get_field, set_field

ROLES = {"dp6", "dp7", "dp8", "autre"}
ROLE_TITLES_FR = {
    "dp6": "DP6 — Insertion du projet dans son environnement",
    "dp7": "DP7 — Photographie situant le terrain dans l'environnement proche",
    "dp8": "DP8 — Photographie situant le terrain dans le paysage lointain",
    "autre": "Photographie complémentaire",
}

MAX_PHOTO_BYTES = 12 * 1024 * 1024


def ingest_photo(session_id: str, filename: str, data: bytes, role: str = "dp7") -> PhotoMeta:
    if role not in ROLES:
        raise ValidationFailed(
            f"Rôle de photo inconnu : « {role} ».",
            "Rôles admis : dp6, dp7, dp8, autre.",
        )
    if len(data) > MAX_PHOTO_BYTES:
        raise ValidationFailed(
            "Photo trop volumineuse (limite 12 Mo).",
            "Réduisez la taille de l'image avant de la téléverser.",
        )
    try:
        img = Image.open(io.BytesIO(data))
        width, height = img.size
    except Exception as exc:
        raise ValidationFailed(
            "Fichier illisible : ce n'est pas une image valide (JPEG/PNG/WebP).",
            "Téléversez une photo au format JPEG ou PNG.",
        ) from exc

    analysis = vision.analyze_photo(data)

    photo_id = uuid.uuid4().hex[:12]
    meta = PhotoMeta(
        id=photo_id,
        session_id=session_id,
        filename=filename,
        role=role,  # type: ignore[arg-type]
        quality_note_fr=analysis["quality_note_fr"],
        materials=analysis["materials"],
        width=width,
        height=height,
        url=f"/api/photos/{photo_id}",
    )
    conn = get_conn()
    conn.execute(
        "INSERT INTO photos (id, session_id, meta_json, data) VALUES (?, ?, ?, ?)",
        (photo_id, session_id, meta.model_dump_json(), data),
    )
    conn.commit()

    # Matériaux existants → brief (source vision) ; jamais de dimension (couche d'état).
    if analysis["materials"]:
        existing = get_field(session_id, "materiaux_existants")
        merged = sorted(set((existing or {}).get("value") or []) | set(analysis["materials"]))
        set_field(session_id, "materiaux_existants", merged, "vision")
    return meta


def list_photos(session_id: str) -> list[PhotoMeta]:
    rows = get_conn().execute(
        "SELECT meta_json FROM photos WHERE session_id = ? ORDER BY created_at",
        (session_id,),
    ).fetchall()
    return [PhotoMeta.model_validate(json.loads(r["meta_json"])) for r in rows]


def get_photo_bytes(photo_id: str) -> tuple[PhotoMeta, bytes]:
    row = get_conn().execute(
        "SELECT meta_json, data FROM photos WHERE id = ?", (photo_id,)
    ).fetchone()
    if row is None:
        raise NotFoundError("Photo introuvable.", "Vérifiez l'identifiant de la photo.")
    return PhotoMeta.model_validate(json.loads(row["meta_json"])), row["data"]


def set_annotation(session_id: str, photo_id: str, annotation: dict) -> PhotoMeta:
    """Annotation d'insertion posée par l'utilisateur (page DP6 du PDF)."""
    meta, _ = get_photo_bytes(photo_id)
    if meta.session_id != session_id:
        raise NotFoundError("Photo introuvable pour cette session.", "Vérifiez la session.")
    meta.annotation = annotation
    conn = get_conn()
    conn.execute(
        "UPDATE photos SET meta_json = ? WHERE id = ?", (meta.model_dump_json(), photo_id)
    )
    conn.commit()
    return meta
