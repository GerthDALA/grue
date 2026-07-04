"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { ParcelCard } from "@/lib/contract";
import { frArea, parcelRef } from "@/lib/format";
import { loadSession } from "@/lib/session";
import { AddressField } from "@/components/AddressField";
import { MapCanvas } from "@/components/map/MapCanvas";
import { StatusLine, ZoneBadge } from "@/components/ui";
import { DEMO_FLAG, bootstrapDemoSession } from "@/lib/demo";

/**
 * /app — address entry, then the product's face: full-bleed map with the
 * fused parcel+law card. One card, nothing else on screen.
 */
export default function AppHome() {
  const [card, setCard] = useState<ParcelCard | null>(null);
  const [hydrated, setHydrated] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  useEffect(() => {
    const stored = loadSession()?.parcel ?? null;
    const wantsDemo =
      DEMO_FLAG || new URLSearchParams(window.location.search).get("demo") === "1";
    if (!stored && wantsDemo) {
      setDemoLoading(true);
      void bootstrapDemoSession()
        .then(() => setCard(loadSession()?.parcel ?? null))
        .catch(() => setCard(null))
        .finally(() => {
          setDemoLoading(false);
          setHydrated(true);
        });
      return;
    }
    setCard(stored);
    setHydrated(true);
  }, []);

  if (demoLoading) {
    return (
      <main className="flex h-full items-center justify-center px-6 pb-24">
        <StatusLine>Préparation de la session vitrine…</StatusLine>
      </main>
    );
  }

  if (!hydrated) return null;

  if (!card) {
    return (
      <main className="mx-auto flex h-full w-full max-w-[680px] flex-col justify-center px-6 pb-24">
        <h1 className="type-display text-[32px] sm:text-[40px]">Où se trouve votre projet ?</h1>
        <p className="mt-3 text-[16px] text-plume">
          Votre parcelle, sa zone au PLU et la règle qui s&apos;applique — d&apos;abord
          l&apos;adresse.
        </p>
        <div className="mt-7">
          <AddressField onResolved={setCard} autoFocus />
        </div>
      </main>
    );
  }

  return (
    <main className="h-full">
      <MapCanvas parcelPolygon={card.parcel_geojson} className="h-full" />
      <ParcelLawCard card={card} />
    </main>
  );
}

function ParcelLawCard({ card }: { card: ParcelCard }) {
  const det = card.determination;
  return (
    <section
      aria-label="Votre parcelle et la règle qui s'applique"
      className="anim-settle absolute inset-x-3 bottom-3 z-20 max-w-full rounded-xl border border-plume-18 bg-aile p-5 shadow-card sm:inset-x-auto sm:bottom-6 sm:left-6 sm:w-[420px] sm:p-6"
      style={{ animationDelay: "500ms" }}
    >
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="type-data text-[15px] font-[500]">
          {parcelRef(card.section, card.numero)}
        </span>
        <span className="type-data text-[15px] text-plume">{frArea(card.contenance_m2)}</span>
        <ZoneBadge code={card.zone_code} type={card.zone_type} />
      </div>

      <h1 className="type-title mt-2 text-[19px] leading-snug">{card.address_label}</h1>
      {card.zone_libelle && <p className="mt-0.5 text-[13.5px] text-plume">{card.zone_libelle}</p>}

      <div className="mt-4 border-t border-plume-18 pt-4">
        {det ? (
          <>
            <p className="text-[15px] leading-relaxed text-encre">{det.verdict_fr}</p>
            <p className="type-data mt-2 text-[12px] text-plume">
              {det.matched_rule_ids.join(" · ")}
              {" — "}
              {det.confidence === "verified" ? (
                <span className="text-roseau">règle vérifiée au corpus</span>
              ) : (
                <span>à confirmer en mairie</span>
              )}
            </p>
            {det.notes_fr.map((n) => (
              <p key={n} className="mt-1.5 text-[13px] leading-snug text-plume">
                {n}
              </p>
            ))}
          </>
        ) : (
          <p className="text-[15px] leading-relaxed text-plume">
            La règle dépend de votre projet : son emprise décide entre travaux libres,
            déclaration préalable et permis. Décrivez-le au greffier.
          </p>
        )}
      </div>

      <Link
        href="/app/projet"
        className="mt-5 inline-flex w-full items-center justify-center rounded-lg bg-couronne px-5 py-3 text-[15px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#a92724]"
      >
        Décrire mon projet
      </Link>

      {card.synthetic && (
        <p className="type-data mt-3 text-center text-[11px] text-plume">
          données de démonstration (jeu synthétique étiqueté)
        </p>
      )}
    </section>
  );
}
