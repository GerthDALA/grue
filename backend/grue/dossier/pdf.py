"""Paquet PDF (GET /api/packet.pdf) — WeasyPrint, A4.

Seul gabarit HTML autorisé du backend (brief §9 : aucun HTML de présentation
hors PDF). Contenu : couverture, DP1, DP2, récapitulatif CERFA, notice, photos
sous leurs rôles DP6/7/8 (avec l'annotation d'insertion posée par l'utilisateur
sur la page DP6), courrier de l'Instructeur.
"""

from __future__ import annotations

import base64

from jinja2 import Template

from ..contract import DossierPayload, InstructeurVerdict
from ..photos import get_photo_bytes

_TEMPLATE = Template(
    """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<style>
  @page { size: A4; margin: 16mm 14mm; @bottom-center { content: "Grue — dossier de démonstration — page " counter(page) " / " counter(pages); font-size: 8pt; color: #8a93a0; } }
  body { font-family: Helvetica, Arial, sans-serif; color: #22303f; font-size: 10.5pt; line-height: 1.45; }
  h1 { font-size: 22pt; margin: 0 0 4mm; }
  h2 { font-size: 14pt; border-bottom: 1.5pt solid #22303f; padding-bottom: 1.5mm; margin: 0 0 5mm; }
  .page { page-break-after: always; }
  .page:last-child { page-break-after: auto; }
  .cover { text-align: left; padding-top: 40mm; }
  .cover .badge { display: inline-block; background: #22303f; color: white; padding: 2mm 5mm; font-size: 11pt; letter-spacing: 1px; }
  .cover table { margin-top: 12mm; border-collapse: collapse; }
  .cover td { padding: 1.5mm 4mm 1.5mm 0; vertical-align: top; }
  .cover td.k { color: #5d6771; }
  .muted { color: #8a93a0; font-size: 9pt; }
  .warn { color: #b3541e; font-weight: bold; }
  .plan img { width: 100%; height: auto; }
  table.cerfa { width: 100%; border-collapse: collapse; }
  table.cerfa th, table.cerfa td { border: 0.5pt solid #b9c2cc; padding: 2mm 3mm; text-align: left; font-size: 9.5pt; }
  table.cerfa th { background: #eef1f4; }
  .notice p { text-align: justify; margin: 0 0 4mm; }
  .photo-frame { position: relative; margin-bottom: 6mm; }
  .photo-frame img.photo { width: 100%; border: 0.5pt solid #22303f; }
  .marker { position: absolute; width: 7mm; height: 7mm; margin: -3.5mm 0 0 -3.5mm; border: 1.2mm solid #b3541e; border-radius: 50%; background: rgba(179,84,30,0.25); }
  .marker-label { position: absolute; background: #b3541e; color: white; font-size: 8.5pt; padding: 0.8mm 2mm; margin-top: 4.5mm; margin-left: -3.5mm; white-space: nowrap; }
  .letter { white-space: pre-wrap; font-size: 10.5pt; }
  .issue { margin: 0 0 2.5mm; padding-left: 4mm; }
  .sev-bloquant { color: #a01818; } .sev-majeur { color: #b3541e; } .sev-mineur { color: #5d6771; }
</style>
</head>
<body>

<div class="page cover">
  <span class="badge">GRUE</span>
  <h1>Déclaration préalable de travaux<br>Dossier de dépôt</h1>
  <table>
    <tr><td class="k">Adresse du terrain</td><td>{{ d.parcel.address_label }}</td></tr>
    <tr><td class="k">Parcelle</td><td>Section {{ d.parcel.section }}, n° {{ d.parcel.numero }} ({{ d.parcel.parcel_id }})</td></tr>
    <tr><td class="k">Zone d'urbanisme</td><td>{{ d.parcel.zone_code or "non déterminée" }} — {{ d.parcel.zone_libelle or "" }}</td></tr>
    {% if d.determination %}<tr><td class="k">Régime</td><td>{{ d.determination.verdict }} — {{ d.determination.verdict_fr }}</td></tr>{% endif %}
    <tr><td class="k">Généré le</td><td>{{ d.generated_at }}</td></tr>
  </table>
  {% if d.parcel.synthetic %}<p class="warn" style="margin-top:12mm">DONNÉES DE DÉMONSTRATION — géométries et fonds de carte synthétiques.</p>{% endif %}
  <p class="muted" style="margin-top:6mm">Document assemblé automatiquement par Grue (prototype). Ne vaut pas dépôt : vérifiez chaque pièce avant transmission à votre mairie.</p>
</div>

{% for piece in svg_pieces %}
<div class="page plan">
  <h2>{{ piece.code }} — {{ piece.title_fr }}</h2>
  <img src="data:image/svg+xml;base64,{{ piece.b64 }}" alt="{{ piece.code }}">
</div>
{% endfor %}

<div class="page">
  <h2>Récapitulatif CERFA 13703 (déclaration préalable)</h2>
  <table class="cerfa">
    <tr><th style="width:16mm">Cadre</th><th>Rubrique</th><th>Valeur</th></tr>
    {% for row in d.cerfa %}
    <tr><td>{{ row.cerfa_ref }}</td><td>{{ row.label_fr }}</td><td>{{ row.value }}</td></tr>
    {% endfor %}
  </table>
  <p class="muted">Les valeurs numériques sont calculées par le système (géométrie du plan de masse et
  brief validé) — jamais issues d'un texte généré.</p>
  {% if d.coherence %}
    <h2 style="margin-top:8mm">Points de cohérence relevés</h2>
    {% for diff in d.coherence %}<p class="warn">{{ diff.message_fr }}</p>{% endfor %}
  {% endif %}
</div>

<div class="page notice">
  <h2>Notice descriptive {% if d.notice_source == "template" %}<span class="muted">(assemblée par gabarit — mode sans IA)</span>{% endif %}</h2>
  {% for para in notice_paragraphs %}<p>{{ para }}</p>{% endfor %}
</div>

{% for photo in photos %}
<div class="page">
  <h2>{{ photo.role_title }}</h2>
  <div class="photo-frame">
    <img class="photo" src="data:{{ photo.mime }};base64,{{ photo.b64 }}" alt="{{ photo.meta.filename }}">
    {% if photo.annotation %}
      <div class="marker" style="left: {{ photo.annotation.x * 100 }}%; top: {{ photo.annotation.y * 100 }}%;"></div>
      <div class="marker-label" style="left: {{ photo.annotation.x * 100 }}%; top: {{ photo.annotation.y * 100 }}%;">{{ photo.annotation.label_fr or "Projet" }}</div>
    {% endif %}
  </div>
  <p class="muted">{{ photo.meta.quality_note_fr }}</p>
  {% if photo.meta.materials %}<p class="muted">Matériaux repérés : {{ photo.meta.materials | join(", ") }}</p>{% endif %}
</div>
{% endfor %}

{% if verdict %}
<div class="page">
  <h2>Relecture de l'instructeur simulé — score {{ verdict.score }}/100 ({{ verdict.decision }})</h2>
  {% for issue in verdict.issues %}
    <p class="issue sev-{{ issue.severity }}">[{{ issue.severity }}]{% if issue.piece %} ({{ issue.piece }}){% endif %} {{ issue.message_fr }}
    {% if issue.suggestion_fr %}<br><span class="muted">→ {{ issue.suggestion_fr }}</span>{% endif %}</p>
  {% endfor %}
  <div class="letter">{{ verdict.letter_fr }}</div>
  {% if verdict.generated_by == "precheck" %}<p class="muted">Verdict assemblé par les contrôles déterministes (mode sans IA).</p>{% endif %}
</div>
{% endif %}

</body>
</html>"""
)

ROLE_ORDER = ["dp6", "dp7", "dp8", "autre"]


def render_packet_pdf(dossier: DossierPayload, verdict: InstructeurVerdict | None) -> bytes:
    from weasyprint import HTML

    from ..photos import ROLE_TITLES_FR

    svg_pieces = [
        {
            "code": p.code,
            "title_fr": p.title_fr,
            "b64": base64.b64encode(p.svg.encode("utf-8")).decode(),
        }
        for p in dossier.pieces
        if p.svg
    ]
    photos = []
    for role in ROLE_ORDER:
        for meta in dossier.photos:
            if meta.role != role:
                continue
            _, data = get_photo_bytes(meta.id)
            mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
            photos.append(
                {
                    "meta": meta,
                    "role_title": ROLE_TITLES_FR[meta.role],
                    "mime": mime,
                    "b64": base64.b64encode(data).decode(),
                    "annotation": meta.annotation,
                }
            )
    html = _TEMPLATE.render(
        d=dossier,
        svg_pieces=svg_pieces,
        notice_paragraphs=[p for p in dossier.notice_fr.split("\n\n") if p.strip()],
        photos=photos,
        verdict=verdict,
    )
    return HTML(string=html).write_pdf()
