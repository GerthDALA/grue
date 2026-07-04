"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import type { InstructeurVerdict } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { loadSession } from "@/lib/session";
import { LetterSheet } from "@/components/LetterSheet";
import { ErrorNote, StatusLine } from "@/components/ui";

const DECISION_FR: Record<InstructeurVerdict["decision"], string> = {
  favorable: "Avis favorable",
  favorable_avec_reserves: "Favorable, avec réserves",
  incomplet: "Dossier incomplet",
};

const SEVERITY_FR: Record<string, { label: string; className: string }> = {
  bloquant: { label: "bloquant", className: "text-couronne" },
  majeur: { label: "majeur", className: "text-encre" },
  mineur: { label: "mineur", className: "text-plume" },
};

/** /app/verdict — the administration speaks: serif letter, sober score. */
export default function VerdictPage() {
  const router = useRouter();
  const [verdict, setVerdict] = useState<InstructeurVerdict | null>(null);
  const [error, setError] = useState<{ errorFr: string; actionFr: string } | null>(null);
  const [packetHref, setPacketHref] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const stored = loadSession();
    if (!stored?.parcel) {
      router.replace("/app");
      return;
    }
    setPacketHref(api.packetUrl(stored.sessionId));
    void (async () => {
      try {
        // Let the moment breathe: the review takes what it takes, at least 1.2 s.
        const [out] = await Promise.all([
          api.runInstructeur(stored.sessionId),
          new Promise((r) => setTimeout(r, 1200)),
        ]);
        setVerdict(out);
      } catch (err) {
        const g = toGrueError(err);
        setError({ errorFr: g.errorFr, actionFr: g.actionFr });
      }
    })();
  }, [router]);

  return (
    <main className="h-full overflow-y-auto">
      <div className="mx-auto w-full max-w-[720px] px-4 py-10 sm:px-6">
        {!verdict && !error && (
          <div className="flex h-[50dvh] items-center justify-center">
            <StatusLine>L&apos;instructeur relit votre dossier…</StatusLine>
          </div>
        )}
        {error && (
          <div className="mx-auto max-w-[480px] pt-16">
            <ErrorNote errorFr={error.errorFr} actionFr={error.actionFr} />
          </div>
        )}
        {verdict && (
          <>
            <LetterSheet
              letterFr={verdict.letter_fr}
              animate
              header={
                <div className="text-right">
                  <p className="type-title text-[16px]">{DECISION_FR[verdict.decision]}</p>
                  <p className="type-data mt-0.5 text-[13px] text-plume">
                    {verdict.score}/100
                  </p>
                </div>
              }
              footer={
                verdict.issues.length > 0 ? (
                  <div className="mt-8 border-t border-plume-18 pt-5">
                    <h2 className="text-[13.5px] font-[550] uppercase tracking-wide text-plume">
                      Points relevés
                    </h2>
                    <ul className="mt-3 space-y-3">
                      {verdict.issues.map((issue) => {
                        const sev = SEVERITY_FR[issue.severity] ?? SEVERITY_FR.mineur;
                        return (
                          <li key={issue.id} className="text-[14.5px] leading-relaxed">
                            <p>
                              <span className={`type-data text-[12px] font-[600] ${sev.className}`}>
                                {sev.label}
                              </span>
                              {issue.piece && (
                                <span className="type-data text-[12px] text-plume">
                                  {" "}
                                  · {issue.piece}
                                </span>
                              )}
                            </p>
                            <p className="mt-0.5">{issue.message_fr}</p>
                            {issue.suggestion_fr && (
                              <p className="mt-0.5 text-[13.5px] text-plume">
                                → {issue.suggestion_fr}
                              </p>
                            )}
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                ) : undefined
              }
            />

            <p className="type-data mt-4 text-center text-[11.5px] text-plume">
              {verdict.generated_by === "agent"
                ? "relecture par un instructeur simulé (IA) — elle ne préjuge pas de la décision de votre mairie"
                : "relecture déterministe (agent indisponible) — elle ne préjuge pas de la décision de votre mairie"}
            </p>

            <div className="no-print mt-8 flex justify-center">
              {packetHref ? (
                <a
                  href={packetHref}
                  className="inline-flex items-center rounded-lg bg-couronne px-6 py-3.5 text-[16px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#a92724]"
                >
                  Télécharger le dossier (PDF)
                </a>
              ) : (
                <div className="text-center">
                  <button
                    type="button"
                    onClick={() => window.print()}
                    className="inline-flex cursor-pointer items-center rounded-lg bg-couronne px-6 py-3.5 text-[16px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#a92724]"
                  >
                    Imprimer le courrier
                  </button>
                  <p className="mt-2 text-[12.5px] text-plume">
                    Mode démonstration sans backend : le paquet PDF complet vient de
                    l&apos;API.
                  </p>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
