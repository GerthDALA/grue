"use client";

import { useState } from "react";
import type { Chip, ChipValue } from "@/lib/contract";
import { SOURCE_LABELS_FR, chipValueLabel } from "@/lib/format";

/**
 * The Change Contract, made visible. Every chip carries its provenance;
 * a user-set value gets the encre underline and the "vous" marker, and is
 * never overwritten by an agent — agent attempts arrive as suggestions.
 */
export function ChipsPanel({
  chips,
  suggestions,
  pulsingFields,
  onEdit,
}: {
  chips: Chip[];
  suggestions: Chip[];
  pulsingFields: Set<string>;
  onEdit: (field: string, value: ChipValue) => Promise<void>;
}) {
  return (
    <div>
      <h2 className="text-[13.5px] font-[550] uppercase tracking-wide text-plume">
        Votre projet, pièce par pièce
      </h2>
      {chips.length === 0 ? (
        <p className="mt-3 text-[14px] leading-relaxed text-plume">
          Chaque valeur extraite de la conversation apparaît ici — et vous pouvez la corriger.
          C&apos;est ce qui remplit le CERFA.
        </p>
      ) : (
        <ul className="mt-3 flex flex-wrap gap-2.5">
          {chips.map((chip) => (
            <ChipItem
              key={chip.field}
              chip={chip}
              pulsing={pulsingFields.has(chip.field)}
              onEdit={onEdit}
            />
          ))}
        </ul>
      )}

      <AddFieldRow chips={chips} onEdit={onEdit} />

      {suggestions.length > 0 && (
        <div className="mt-6">
          <h3 className="text-[13.5px] font-[550] uppercase tracking-wide text-plume">
            Suggestions du greffier
          </h3>
          <p className="mt-1 text-[13px] text-plume">
            Vos valeurs restent les vôtres — le greffier propose, vous décidez.
          </p>
          <ul className="mt-2.5 space-y-2">
            {suggestions.map((s, i) => (
              <li
                key={`${s.field}-${i}`}
                className="flex items-center justify-between gap-3 rounded-lg border border-plume-18 bg-aile px-3 py-2"
              >
                <span className="min-w-0 text-[14px]">
                  <span className="text-plume">{s.label_fr} : </span>
                  <span className="type-data">{chipValueLabel(s.value, s.unit)}</span>
                </span>
                <button
                  type="button"
                  onClick={() => void onEdit(s.field, s.value)}
                  className="shrink-0 cursor-pointer text-[13.5px] font-[550] text-encre underline decoration-plume-40 underline-offset-2 hover:decoration-encre"
                >
                  Appliquer
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

/* Direct entry (PUT /api/fields) — the documented path when you'd rather
   type the value than converse, or when the agent is unavailable. */

const ADDABLE_FIELDS: { field: string; label: string; numeric: boolean; options?: string[] }[] = [
  {
    field: "archetype",
    label: "Type de projet",
    numeric: false,
    options: ["abri", "piscine", "extension", "cloture", "facade"],
  },
  { field: "emprise_m2", label: "Emprise au sol (m²)", numeric: true },
  { field: "largeur_m", label: "Largeur (m)", numeric: true },
  { field: "longueur_m", label: "Longueur (m)", numeric: true },
  { field: "hauteur_m", label: "Hauteur (m)", numeric: true },
  { field: "surface_existante_m2", label: "Surface existante (m²)", numeric: true },
  { field: "materiaux_projet", label: "Matériaux du projet", numeric: false },
  { field: "couleur_projet", label: "Couleur du projet", numeric: false },
];

function AddFieldRow({
  chips,
  onEdit,
}: {
  chips: Chip[];
  onEdit: (field: string, value: ChipValue) => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const available = ADDABLE_FIELDS.filter((f) => !chips.some((c) => c.field === f.field));
  const [field, setField] = useState(available[0]?.field ?? "");
  const [value, setValue] = useState("");
  if (available.length === 0) return null;
  const selected = available.find((f) => f.field === field) ?? available[0];

  async function commit() {
    const trimmed = value.trim();
    if (!trimmed) return;
    const v: ChipValue = selected.numeric ? Number(trimmed.replace(",", ".")) : trimmed;
    if (selected.numeric && Number.isNaN(v)) return;
    await onEdit(selected.field, v);
    setValue("");
    setOpen(false);
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="mt-3 cursor-pointer text-[13.5px] text-plume underline decoration-plume-40 underline-offset-2 transition-colors duration-150 hover:text-encre"
      >
        Ajouter une valeur moi-même
      </button>
    );
  }

  return (
    <div className="mt-3 flex flex-wrap items-center gap-2">
      <select
        aria-label="Champ à renseigner"
        value={selected.field}
        onChange={(e) => {
          setField(e.target.value);
          setValue("");
        }}
        className="rounded-lg border border-plume-40 bg-aile px-2.5 py-1.5 text-[13.5px] outline-none focus:border-encre"
      >
        {available.map((f) => (
          <option key={f.field} value={f.field}>
            {f.label}
          </option>
        ))}
      </select>
      {selected.options ? (
        <select
          aria-label="Valeur"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          className="rounded-lg border border-plume-40 bg-aile px-2.5 py-1.5 text-[13.5px] outline-none focus:border-encre"
        >
          <option value="">choisir…</option>
          {selected.options.map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
      ) : (
        <input
          aria-label="Valeur"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && void commit()}
          inputMode={selected.numeric ? "decimal" : "text"}
          className="w-28 rounded-lg border border-plume-40 bg-aile px-2.5 py-1.5 text-[13.5px] outline-none focus:border-encre"
        />
      )}
      <button
        type="button"
        onClick={() => void commit()}
        className="cursor-pointer rounded-lg border border-plume-40 px-3 py-1.5 text-[13px] font-[550] transition-colors duration-150 hover:border-encre"
      >
        OK
      </button>
      <button
        type="button"
        onClick={() => setOpen(false)}
        aria-label="Annuler"
        className="cursor-pointer px-1 text-[13px] text-plume hover:text-encre"
      >
        Annuler
      </button>
    </div>
  );
}

function ChipItem({
  chip,
  pulsing,
  onEdit,
}: {
  chip: Chip;
  pulsing: boolean;
  onEdit: (field: string, value: ChipValue) => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const isUser = chip.source === "user";
  const numeric = typeof chip.value === "number";

  async function commit() {
    setEditing(false);
    const trimmed = draft.trim();
    if (!trimmed || trimmed === String(chip.value)) return;
    const value: ChipValue = numeric ? Number(trimmed.replace(",", ".")) : trimmed;
    if (numeric && Number.isNaN(value)) return;
    await onEdit(chip.field, value);
  }

  return (
    <li
      className={`inline-flex items-baseline gap-2 rounded-lg border border-plume-18 bg-aile px-3 py-2 ${
        pulsing ? "anim-chip-pulse" : ""
      }`}
    >
      {editing && chip.editable ? (
        <input
          autoFocus
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={() => void commit()}
          onKeyDown={(e) => {
            if (e.key === "Enter") void commit();
            if (e.key === "Escape") setEditing(false);
          }}
          size={Math.max(4, draft.length)}
          aria-label={`Modifier ${chip.label_fr}`}
          className="type-data w-auto min-w-12 border-b-2 border-encre bg-transparent text-[15px] font-[500] outline-none"
        />
      ) : (
        <button
          type="button"
          disabled={!chip.editable}
          onClick={() => {
            setDraft(String(chip.value ?? ""));
            setEditing(true);
          }}
          title={chip.editable ? "Corriger cette valeur" : undefined}
          className={`type-data text-[15px] font-[500] ${
            isUser ? "border-b-2 border-encre" : ""
          } ${chip.editable ? "cursor-pointer hover:opacity-70" : "cursor-default"}`}
        >
          {chipValueLabel(chip.value, chip.unit)}
        </button>
      )}
      <span className="text-[13px] text-plume">{chip.label_fr}</span>
      {isUser && (
        <span className="type-data rounded bg-plume-08 px-1.5 py-0.5 text-[11px] text-encre">
          {SOURCE_LABELS_FR.user}
        </span>
      )}
    </li>
  );
}
