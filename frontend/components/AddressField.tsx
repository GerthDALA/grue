"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import type { ParcelCard } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { saveSession } from "@/lib/session";
import { ErrorNote, StatusLine } from "@/components/ui";

export const DEMO_ADDRESSES = [
  "10 Rue de Kérampont 22300 Lannion",
  "8 Rue Aristide Briand 88000 Épinal",
];

/**
 * The signature element: the real address field. A submit creates a fresh
 * project session, resolves address → parcel → zone, persists it, and hands
 * the ParcelCard to the parent. Shared by the landing hero and /app.
 */
export function AddressField({
  onResolved,
  autoFocus = false,
  initialValue = "",
  buttonLabel = "Vérifier mon adresse",
}: {
  onResolved: (card: ParcelCard) => void;
  autoFocus?: boolean;
  initialValue?: string;
  buttonLabel?: string;
}) {
  const [value, setValue] = useState(initialValue);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Consultation du cadastre…");
  const [error, setError] = useState<{ errorFr: string; actionFr: string } | null>(null);
  const statusTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (statusTimer.current) clearTimeout(statusTimer.current);
    };
  }, []);

  async function resolve(address: string) {
    const trimmed = address.trim();
    if (trimmed.length < 5) {
      setError({
        errorFr: "L'adresse est trop courte pour être trouvée.",
        actionFr: "Indiquez le numéro, la rue et la commune (ex. 10 rue de Kérampont, Lannion).",
      });
      return;
    }
    setError(null);
    setBusy(true);
    setStatus("Consultation du cadastre…");
    statusTimer.current = setTimeout(
      () => setStatus("Lecture du plan local d'urbanisme…"),
      1400,
    );
    try {
      const sessionId = await api.createSession();
      const card = await api.resolve(sessionId, trimmed);
      saveSession({
        sessionId: card.session_id ?? sessionId,
        address: card.address_label,
        parcel: card,
        placement: null,
        briefComplete: false,
      });
      onResolved(card);
    } catch (err) {
      const e = toGrueError(err);
      setError({ errorFr: e.errorFr, actionFr: e.actionFr });
    } finally {
      if (statusTimer.current) clearTimeout(statusTimer.current);
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void resolve(value);
  }

  return (
    <div>
      <form
        onSubmit={onSubmit}
        className="flex flex-col gap-2 rounded-xl border border-plume-18 bg-aile p-2 shadow-card sm:flex-row sm:items-center"
      >
        <label htmlFor="grue-address" className="sr-only">
          Votre adresse
        </label>
        <input
          id="grue-address"
          type="text"
          inputMode="text"
          autoComplete="street-address"
          autoFocus={autoFocus}
          placeholder="10 rue de Kérampont, Lannion"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          disabled={busy}
          className="min-w-0 flex-1 bg-transparent px-3 py-2.5 text-[17px] text-encre outline-none placeholder:text-plume-40"
        />
        <button
          type="submit"
          disabled={busy}
          className="inline-flex shrink-0 items-center justify-center rounded-lg bg-couronne px-5 py-3 text-[15px] font-[550] leading-none text-aile transition-colors duration-150 ease-out hover:bg-[#a92724] disabled:opacity-60"
        >
          {buttonLabel}
        </button>
      </form>

      <div className="mt-3 min-h-[24px]">
        {busy && <StatusLine>{status}</StatusLine>}
        {!busy && error && <ErrorNote errorFr={error.errorFr} actionFr={error.actionFr} />}
        {!busy && !error && (
          <p className="text-[13px] text-plume">
            Adresses de démonstration :{" "}
            {DEMO_ADDRESSES.map((a, i) => (
              <span key={a}>
                {i > 0 && <span> · </span>}
                <button
                  type="button"
                  onClick={() => {
                    setValue(a);
                    void resolve(a);
                  }}
                  className="type-data cursor-pointer text-[12.5px] text-plume underline decoration-plume-40 underline-offset-2 transition-colors duration-150 hover:text-encre"
                >
                  {a}
                </button>
              </span>
            ))}
          </p>
        )}
      </div>
    </div>
  );
}
