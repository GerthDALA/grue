"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import type { DossierPayload } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { loadSession } from "@/lib/session";
import { DossierReport } from "@/components/report/DossierReport";
import { ErrorNote, StatusLine } from "@/components/ui";

/** /app/dossier — the assembled report, rendered entirely client-side. */
export default function DossierPage() {
  const router = useRouter();
  const [payload, setPayload] = useState<DossierPayload | null>(null);
  const [error, setError] = useState<{ errorFr: string; actionFr: string } | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const load = useCallback(async (sid: string) => {
    setError(null);
    try {
      setPayload(await api.getDossier(sid));
    } catch (err) {
      const g = toGrueError(err);
      setError({ errorFr: g.errorFr, actionFr: g.actionFr });
    }
  }, []);

  useEffect(() => {
    const stored = loadSession();
    if (!stored?.parcel) {
      router.replace("/app");
      return;
    }
    setSessionId(stored.sessionId);
    void load(stored.sessionId);
  }, [router, load]);

  async function editNotice(text: string) {
    if (!sessionId) return;
    await api.setField(sessionId, "notice_fr", text);
    await load(sessionId);
  }

  return (
    <main className="h-full overflow-y-auto">
      <div className="mx-auto w-full max-w-[820px] px-4 py-8 sm:px-6">
        {!payload && !error && (
          <div className="flex h-[50dvh] items-center justify-center">
            <StatusLine>Assemblage du dossier — CERFA, plans, notice…</StatusLine>
          </div>
        )}
        {error && (
          <div className="mx-auto max-w-[480px] pt-16">
            <ErrorNote errorFr={error.errorFr} actionFr={error.actionFr} />
          </div>
        )}
        {payload && (
          <>
            <div className="no-print mb-6 flex items-center justify-between gap-4">
              <div>
                <h1 className="type-display text-[24px]">Votre dossier, assemblé</h1>
                <p className="mt-1 text-[14px] text-plume">
                  Relisez chaque pièce — puis passez-le à l&apos;instructeur simulé.
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-3">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="cursor-pointer text-[13.5px] text-plume transition-colors duration-150 hover:text-encre"
                >
                  Imprimer
                </button>
                <Link
                  href="/app/verdict"
                  className="inline-flex items-center rounded-lg bg-encre px-5 py-2.5 text-[14.5px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#2b2e36]"
                >
                  Relecture par l&apos;instructeur
                </Link>
              </div>
            </div>
            <DossierReport payload={payload} onEditNotice={editNotice} />
            <div className="no-print mt-8 flex justify-end">
              <Link
                href="/app/verdict"
                className="inline-flex items-center rounded-lg bg-encre px-5 py-3 text-[15px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#2b2e36]"
              >
                Relecture par l&apos;instructeur
              </Link>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
