"use client";

import { useRef, useState } from "react";
import type { PhotoMeta, PhotoRole } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { StatusLine } from "@/components/ui";

/**
 * The capture guide: three shot types as small line diagrams. Vision quality
 * notes render as one quiet line under the thumbnail — never a modal.
 */
const SHOTS: { role: PhotoRole; title: string; hint: string; diagram: React.ReactNode }[] = [
  {
    role: "dp6",
    title: "Façade frontale",
    hint: "Face au mur concerné, appareil à hauteur d'yeux.",
    diagram: (
      // house front, straight on
      <svg viewBox="0 0 64 44" className="h-10 w-14" aria-hidden="true">
        <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round">
          <path d="M14 20 L32 8 L50 20 V38 H14 Z" />
          <rect x="28" y="26" width="8" height="12" />
        </g>
      </svg>
    ),
  },
  {
    role: "dp7",
    title: "Vue proche",
    hint: "À quelques mètres : le terrain du projet et ce qui l'entoure.",
    diagram: (
      // house + tree, three-quarter
      <svg viewBox="0 0 64 44" className="h-10 w-14" aria-hidden="true">
        <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round">
          <path d="M8 22 L22 12 L36 22 V38 H8 Z" />
          <circle cx="49" cy="22" r="7" />
          <path d="M49 29 V38" />
        </g>
      </svg>
    ),
  },
  {
    role: "dp8",
    title: "Vue lointaine",
    hint: "Depuis la rue : la maison dans son environnement.",
    diagram: (
      // street horizon, small house
      <svg viewBox="0 0 64 44" className="h-10 w-14" aria-hidden="true">
        <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round">
          <path d="M4 34 H60" />
          <path d="M24 34 V26 L30 21 L36 26 V34" />
          <path d="M46 34 V28 M50 34 V28" />
        </g>
      </svg>
    ),
  },
];

export function PhotoGuide({
  sessionId,
  photos,
  onUploaded,
}: {
  sessionId: string;
  photos: PhotoMeta[];
  onUploaded: (photo: PhotoMeta) => void;
}) {
  return (
    <div>
      <h2 className="text-[13.5px] font-[550] uppercase tracking-wide text-plume">
        Photos du dossier <span className="normal-case">(DP6 · DP7 · DP8)</span>
      </h2>
      <ul className="mt-3 space-y-2.5">
        {SHOTS.map((shot) => (
          <PhotoSlot
            key={shot.role}
            shot={shot}
            sessionId={sessionId}
            photo={photos.find((p) => p.role === shot.role) ?? null}
            onUploaded={onUploaded}
          />
        ))}
      </ul>
    </div>
  );
}

function PhotoSlot({
  shot,
  sessionId,
  photo,
  onUploaded,
}: {
  shot: (typeof SHOTS)[number];
  sessionId: string;
  photo: PhotoMeta | null;
  onUploaded: (photo: PhotoMeta) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onFile(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      onUploaded(await api.uploadPhoto(sessionId, shot.role, file));
    } catch (err) {
      setError(toGrueError(err).errorFr);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="rounded-lg border border-plume-18 bg-aile p-3">
      <div className="flex items-center gap-3">
        {photo ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={photo.url}
            alt={`Photo ${shot.title}`}
            className="h-12 w-16 shrink-0 rounded object-cover"
          />
        ) : (
          <span className="flex h-12 w-16 shrink-0 items-center justify-center rounded bg-plume-08 text-plume">
            {shot.diagram}
          </span>
        )}
        <div className="min-w-0 flex-1">
          <p className="text-[14.5px] font-[550] leading-tight">{shot.title}</p>
          <p className="mt-0.5 text-[12.5px] leading-snug text-plume">{shot.hint}</p>
        </div>
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={busy}
          className="shrink-0 cursor-pointer rounded-lg border border-plume-40 px-3 py-1.5 text-[13px] font-[500] transition-colors duration-150 hover:border-plume disabled:opacity-50"
        >
          {photo ? "Remplacer" : "Ajouter"}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png"
          className="hidden"
          onChange={(e) => void onFile(e.target.files?.[0])}
        />
      </div>
      {busy && (
        <div className="mt-2">
          <StatusLine>Lecture de la photo…</StatusLine>
        </div>
      )}
      {photo?.quality_note_fr && !busy && (
        <p className="mt-2 text-[12.5px] leading-snug text-plume">{photo.quality_note_fr}</p>
      )}
      {photo && photo.materials.length > 0 && (
        <p className="type-data mt-1 text-[12px] text-plume">
          matériaux repérés : {photo.materials.join(", ")}
        </p>
      )}
      {error && <p className="mt-2 text-[12.5px] text-couronne">{error}</p>}
    </li>
  );
}
