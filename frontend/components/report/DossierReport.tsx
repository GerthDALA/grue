"use client";

import { useState } from "react";
import type { DossierPayload, PhotoMeta, PlanPiece } from "@/lib/contract";
import { chipValueLabel, frArea, frDateTime, parcelRef } from "@/lib/format";
import { CraneMark } from "@/components/CraneMark";
import { ZoneBadge } from "@/components/ui";

/**
 * The Heron pattern: the backend sends a typed DossierPayload and zero
 * presentation; this tree renders the entire report. The DP1/DP2 SVG strings
 * are the one exception (deterministic geometry is backend-owned) — they are
 * framed and captioned here, never modified.
 */
export function DossierReport({
  payload,
  onEditNotice,
}: {
  payload: DossierPayload;
  onEditNotice?: (text: string) => Promise<void>;
}) {
  return (
    <article className="space-y-6">
      <ReportHeader payload={payload} />
      {payload.coherence.length > 0 && <CoherenceBlock payload={payload} />}
      <PiecesChecklist pieces={payload.pieces} />
      {payload.pieces
        .filter((p): p is PlanPiece & { svg: string } => Boolean(p.svg))
        .map((piece) => (
          <PlanFrame key={piece.code} piece={piece} synthetic={payload.parcel.synthetic} />
        ))}
      <CerfaTable payload={payload} />
      <NoticeSection payload={payload} onEditNotice={onEditNotice} />
      <PhotoSection photos={payload.photos} />
    </article>
  );
}

function Sheet({
  title,
  code,
  children,
  className,
}: {
  title: string;
  code?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`print-sheet print-avoid-break rounded-xl border border-plume-18 bg-aile p-6 shadow-card sm:p-8 ${className ?? ""}`}
    >
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="type-title text-[19px]">{title}</h2>
        {code && <span className="type-data text-[12.5px] text-plume">{code}</span>}
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

function ReportHeader({ payload }: { payload: DossierPayload }) {
  const { parcel, determination } = payload;
  return (
    <header className="print-sheet rounded-xl border border-plume-18 bg-aile p-6 shadow-card sm:p-8">
      <div className="flex items-start justify-between gap-4">
        <CraneMark size={16} className="text-plume" />
        <p className="type-data text-[12px] text-plume">
          dossier assemblé le {frDateTime(payload.generated_at)}
        </p>
      </div>
      <h1 className="type-display mt-5 text-[26px] sm:text-[30px]">
        Déclaration préalable de travaux
      </h1>
      <p className="mt-2 text-[16px] text-encre">{parcel.address_label}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2.5">
        <span className="type-data text-[14px]">{parcelRef(parcel.section, parcel.numero)}</span>
        <span className="type-data text-[14px] text-plume">{frArea(parcel.contenance_m2)}</span>
        <ZoneBadge code={parcel.zone_code} type={parcel.zone_type} />
        {payload.archetype && (
          <span className="type-data rounded-md bg-plume-08 px-2 py-0.5 text-[12.5px]">
            {payload.archetype}
          </span>
        )}
      </div>
      {determination && (
        <p className="mt-4 border-t border-plume-18 pt-4 text-[15px] leading-relaxed">
          {determination.verdict_fr}
        </p>
      )}
      {parcel.synthetic && (
        <p className="type-data mt-3 text-[11.5px] text-plume">
          données de démonstration (jeu synthétique étiqueté)
        </p>
      )}
    </header>
  );
}

function CoherenceBlock({ payload }: { payload: DossierPayload }) {
  return (
    <div
      role="alert"
      className="print-avoid-break rounded-xl border border-plume-18 bg-couronne-08 p-5"
    >
      <p className="text-[14px] font-[600] text-couronne">
        Le dossier n&apos;est pas cohérent — l&apos;instructeur le verra aussi.
      </p>
      <ul className="mt-2 space-y-1.5">
        {payload.coherence.map((c) => (
          <li key={c.field} className="text-[14px] leading-snug text-encre">
            {c.message_fr}
          </li>
        ))}
      </ul>
    </div>
  );
}

const STATUS_FR: Record<string, { label: string; className: string }> = {
  pret: { label: "prête", className: "text-roseau" },
  bientot: { label: "bientôt — hors périmètre de la démo", className: "text-plume" },
  manquant: { label: "manquante", className: "text-couronne" },
};

function PiecesChecklist({ pieces }: { pieces: PlanPiece[] }) {
  return (
    <Sheet title="Pièces du dossier">
      <ul className="divide-y divide-plume-18">
        {pieces.map((p) => {
          const status = STATUS_FR[p.status] ?? STATUS_FR.bientot;
          return (
            <li key={p.code} className="flex items-baseline justify-between gap-4 py-2.5">
              <span className="flex min-w-0 items-baseline gap-3">
                <span className="type-data w-9 shrink-0 text-[13px]">{p.code}</span>
                <span className="text-[14.5px]">{p.title_fr}</span>
              </span>
              <span className={`shrink-0 text-[13.5px] font-[550] ${status.className}`}>
                {p.status === "pret" && "✓ "}
                {status.label}
              </span>
            </li>
          );
        })}
      </ul>
    </Sheet>
  );
}

function PlanFrame({ piece, synthetic }: { piece: PlanPiece & { svg: string }; synthetic: boolean }) {
  return (
    <Sheet title={piece.title_fr} code={piece.code} className="print-break">
      <div
        className="overflow-x-auto rounded-lg border border-plume-18 [&_svg]:h-auto [&_svg]:w-full"
        // Backend-owned deterministic geometry, framed as-is (contract §6).
        dangerouslySetInnerHTML={{ __html: piece.svg }}
      />
      <p className="type-data mt-2 text-[11.5px] text-plume">
        document généré par calcul{piece.generated_at ? ` · ${frDateTime(piece.generated_at)}` : ""}
        {synthetic ? " · fond de démonstration" : ""}
      </p>
    </Sheet>
  );
}

function CerfaTable({ payload }: { payload: DossierPayload }) {
  return (
    <Sheet title="Synthèse CERFA 13703*13">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-[14px]">
          <thead>
            <tr className="border-b border-plume-18 text-[12.5px] uppercase tracking-wide text-plume">
              <th className="w-14 py-2 pr-3 font-[550]">Réf.</th>
              <th className="py-2 pr-3 font-[550]">Champ</th>
              <th className="py-2 font-[550]">Valeur</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-plume-18">
            {payload.cerfa.map((f) => (
              <tr key={f.cerfa_ref}>
                <td className="type-data py-2.5 pr-3 text-[12.5px] text-plume">{f.cerfa_ref}</td>
                <td className="py-2.5 pr-3 text-plume">{f.label_fr}</td>
                <td className="py-2.5">
                  <span className={typeof f.value === "number" ? "type-data text-[13.5px]" : ""}>
                    {chipValueLabel(f.value)}
                  </span>
                  {f.computed && (
                    <span className="type-data ml-2 rounded bg-plume-08 px-1.5 py-0.5 text-[10.5px] text-plume">
                      calculé
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Sheet>
  );
}

function NoticeSection({
  payload,
  onEditNotice,
}: {
  payload: DossierPayload;
  onEditNotice?: (text: string) => Promise<void>;
}) {
  // A user-corrected notice lives in the brief under the Change Contract.
  const userNotice =
    payload.field_sources["notice_fr"] === "user" &&
    typeof payload.brief["notice_fr"] === "string"
      ? (payload.brief["notice_fr"] as string)
      : null;
  const text = userNotice ?? payload.notice_fr;
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(text);
  const [saving, setSaving] = useState(false);

  return (
    <Sheet title="Notice descriptive" code="DP11">
      <div className="space-y-3 text-[15px] leading-relaxed">
        {editing ? (
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={Math.max(6, draft.split("\n").length + 2)}
            aria-label="Notice descriptive"
            className="w-full rounded-lg border border-plume-40 bg-aile p-3 text-[15px] leading-relaxed outline-none focus:border-encre"
          />
        ) : (
          text.split(/\n{2,}/).map((para, i) => <p key={i}>{para}</p>)
        )}
      </div>
      <div className="no-print mt-4 flex items-center gap-4 border-t border-plume-18 pt-3">
        <p className="type-data flex-1 text-[11.5px] text-plume">
          {userNotice
            ? "corrigée par vous"
            : payload.notice_source === "agent"
              ? "rédigée par l'agent — relisez avant dépôt"
              : "gabarit déterministe (agent indisponible)"}
        </p>
        {onEditNotice &&
          (editing ? (
            <>
              <button
                type="button"
                disabled={saving}
                onClick={async () => {
                  setSaving(true);
                  try {
                    await onEditNotice(draft);
                    setEditing(false);
                  } finally {
                    setSaving(false);
                  }
                }}
                className="cursor-pointer text-[13.5px] font-[550] text-encre underline underline-offset-2 disabled:opacity-50"
              >
                {saving ? "Enregistrement…" : "Enregistrer"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setDraft(text);
                  setEditing(false);
                }}
                className="cursor-pointer text-[13.5px] text-plume hover:text-encre"
              >
                Annuler
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => {
                setDraft(text);
                setEditing(true);
              }}
              className="cursor-pointer text-[13.5px] font-[550] text-encre underline decoration-plume-40 underline-offset-2 hover:decoration-encre"
            >
              Corriger la notice
            </button>
          ))}
      </div>
    </Sheet>
  );
}

const ROLE_TITLES: Record<string, string> = {
  dp6: "DP6 — Document graphique d'insertion",
  dp7: "DP7 — Environnement proche",
  dp8: "DP8 — Environnement lointain",
  autre: "Photo complémentaire",
};

function PhotoSection({ photos }: { photos: PhotoMeta[] }) {
  if (photos.length === 0) {
    return (
      <Sheet title="Photographies">
        <p className="text-[14.5px] leading-relaxed text-plume">
          Aucune photo dans le dossier. Ajoutez la façade, la vue proche et la vue lointaine
          depuis l&apos;étape «&nbsp;Projet&nbsp;» — la mairie les exige (DP6 à DP8).
        </p>
      </Sheet>
    );
  }
  return (
    <Sheet title="Photographies" code="DP6–DP8">
      <div className="grid gap-5 sm:grid-cols-2">
        {photos.map((photo) => (
          <figure key={photo.id} className="print-avoid-break">
            <div className="relative overflow-hidden rounded-lg border border-plume-18">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={photo.url} alt={ROLE_TITLES[photo.role]} className="w-full object-cover" />
              {photo.annotation && (
                <span
                  className="absolute flex -translate-x-1/2 -translate-y-1/2 items-center gap-1"
                  style={{
                    left: `${photo.annotation.x * 100}%`,
                    top: `${photo.annotation.y * 100}%`,
                  }}
                >
                  <span className="size-2.5 rounded-full border-2 border-aile bg-encre" />
                  <span className="type-data rounded bg-aile/95 px-1.5 py-0.5 text-[11px]">
                    {photo.annotation.label_fr}
                  </span>
                </span>
              )}
            </div>
            <figcaption className="mt-1.5">
              <p className="text-[13.5px] font-[550]">{ROLE_TITLES[photo.role]}</p>
              {photo.quality_note_fr && (
                <p className="mt-0.5 text-[12.5px] leading-snug text-plume">
                  {photo.quality_note_fr}
                </p>
              )}
            </figcaption>
          </figure>
        ))}
      </div>
    </Sheet>
  );
}
