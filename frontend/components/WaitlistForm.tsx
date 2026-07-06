"use client";

import { FormEvent, useState } from "react";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { ErrorNote, StatusLine } from "@/components/ui";

const PROJECT_TYPES = [
  { value: "abri", label: "Abri de jardin" },
  { value: "piscine", label: "Piscine" },
  { value: "extension", label: "Extension" },
  { value: "facade", label: "Façade / ouvertures" },
  { value: "cloture", label: "Clôture" },
  { value: "autre", label: "Autre projet" },
];

export function WaitlistForm() {
  const [email, setEmail] = useState("");
  const [projectType, setProjectType] = useState("abri");
  const [commune, setCommune] = useState("");
  const [busy, setBusy] = useState(false);
  const [position, setPosition] = useState<number | null>(null);
  const [error, setError] = useState<{ errorFr: string; actionFr: string } | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const out = await api.joinWaitlist(email, projectType, commune || undefined);
      setPosition(out.position);
    } catch (err) {
      const g = toGrueError(err);
      setError({ errorFr: g.errorFr, actionFr: g.actionFr });
    } finally {
      setBusy(false);
    }
  }

  if (position !== null) {
    return (
      <div className="anim-settle rounded-xl border border-plume-18 bg-aile p-8 text-center shadow-card">
        <p className="type-display text-[28px]">
          Vous êtes le n°&nbsp;<span className="type-data font-[600]">{position}</span> sur la
          liste.
        </p>
        <p className="mt-3 text-[15px] text-plume">
          Vous recevrez votre accès par e-mail, dans l&apos;ordre d&apos;inscription. Rien
          d&apos;autre — pas de newsletter.
        </p>
      </div>
    );
  }

  return (
    <form
      onSubmit={onSubmit}
      className="rounded-xl border border-plume-18 bg-aile p-6 shadow-card sm:p-8"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label htmlFor="wl-email" className="text-[13.5px] font-[500] text-plume">
            Votre e-mail
          </label>
          <input
            id="wl-email"
            type="email"
            required
            autoComplete="email"
            placeholder="camille@exemple.fr"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-plume-40 bg-aile px-3.5 py-2.5 text-[16px] outline-none transition-colors duration-150 placeholder:text-plume-40 focus:border-encre"
          />
        </div>
        <div>
          <label htmlFor="wl-type" className="text-[13.5px] font-[500] text-plume">
            Votre projet
          </label>
          <select
            id="wl-type"
            value={projectType}
            onChange={(e) => setProjectType(e.target.value)}
            className="mt-1.5 w-full appearance-none rounded-lg border border-plume-40 bg-aile px-3.5 py-2.5 text-[16px] outline-none transition-colors duration-150 focus:border-encre"
          >
            {PROJECT_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="wl-commune" className="text-[13.5px] font-[500] text-plume">
            Votre commune <span className="font-normal text-plume-40">(facultatif)</span>
          </label>
          <input
            id="wl-commune"
            type="text"
            autoComplete="address-level2"
            placeholder="Lannion"
            value={commune}
            onChange={(e) => setCommune(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-plume-40 bg-aile px-3.5 py-2.5 text-[16px] outline-none transition-colors duration-150 placeholder:text-plume-40 focus:border-encre"
          />
        </div>
      </div>

      <div className="mt-6 flex flex-col items-start gap-3">
        {busy ? (
          <StatusLine>Inscription en cours…</StatusLine>
        ) : (
          <button
            type="submit"
            className="inline-flex items-center justify-center rounded-lg bg-couronne px-6 py-3.5 text-[16px] font-[550] leading-none text-aile transition-colors duration-150 ease-out hover:bg-[#a92724]"
          >
            Recevoir mon accès
          </button>
        )}
        {error && <ErrorNote errorFr={error.errorFr} actionFr={error.actionFr} />}
        <p className="text-[13px] text-plume">
          Votre position est réelle : c&apos;est votre rang d&apos;inscription.
        </p>
      </div>
    </form>
  );
}
