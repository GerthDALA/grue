"""M3 — photos : rôles typés, note qualité, matériaux vision, jamais de mesure."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from grue.agents import vision
from grue.photos import get_photo_bytes, ingest_photo, list_photos, set_annotation
from grue.state import create_session, get_field


def jpeg_bytes(w=800, h=600, color=(180, 170, 150)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format="JPEG")
    return buf.getvalue()


def test_vision_schema_has_no_dimensional_field():
    # Rejet AU NIVEAU DU SCHÉMA : aucune dimension ne peut sortir d'une photo.
    props = vision._SCHEMA["properties"]
    assert set(props) == {"materials", "colors", "quality_note_fr"}
    assert vision._SCHEMA["additionalProperties"] is False


def test_ingest_photo_without_api_key_uses_labeled_heuristic():
    s = create_session()
    meta = ingest_photo(s, "facade.jpg", jpeg_bytes(), role="dp6")
    assert meta.role == "dp6"
    assert meta.width == 800 and meta.height == 600
    assert "sans IA" in meta.quality_note_fr  # repli heuristique assumé
    assert meta.url == f"/api/photos/{meta.id}"
    stored, data = get_photo_bytes(meta.id)
    assert stored.filename == "facade.jpg" and len(data) > 100


def test_vision_materials_feed_brief_with_vision_source(monkeypatch):
    monkeypatch.setattr(
        vision,
        "analyze_photo",
        lambda data: {
            "materials": ["enduit blanc", "ardoise"],
            "colors": ["blanc"],
            "quality_note_fr": "Photo nette et bien cadrée.",
            "analysis_source": "vision",
        },
    )
    s = create_session()
    meta = ingest_photo(s, "maison.jpg", jpeg_bytes(), role="dp7")
    assert meta.materials == ["enduit blanc", "ardoise"]
    field = get_field(s, "materiaux_existants")
    assert field["source"] == "vision"
    assert set(field["value"]) == {"ardoise", "enduit blanc"}


def test_invalid_role_and_invalid_bytes_rejected():
    from grue.errors import ValidationFailed

    s = create_session()
    with pytest.raises(ValidationFailed):
        ingest_photo(s, "x.jpg", jpeg_bytes(), role="dp99")
    with pytest.raises(ValidationFailed):
        ingest_photo(s, "x.txt", b"pas une image", role="dp6")


def test_annotation_round_trip():
    s = create_session()
    meta = ingest_photo(s, "site.jpg", jpeg_bytes(), role="dp6")
    updated = set_annotation(s, meta.id, {"x": 0.42, "y": 0.61, "label_fr": "Abri projeté ici"})
    assert updated.annotation == {"x": 0.42, "y": 0.61, "label_fr": "Abri projeté ici"}
    assert list_photos(s)[0].annotation["label_fr"] == "Abri projeté ici"
