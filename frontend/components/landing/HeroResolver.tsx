"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { ParcelCard } from "@/lib/contract";
import { frArea, parcelRef } from "@/lib/format";
import { AddressField } from "@/components/AddressField";
import { ParcelSketch } from "@/components/ParcelSketch";
import { ZoneBadge } from "@/components/ui";

/**
 * The hero is the product: the visitor's own parcel resolves right here.
 * On resolve, the outline draws itself and the parcel+rule card settles in.
 */
export function HeroResolver() {
  const [card, setCard] = useState<ParcelCard | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (card && resultRef.current) {
      resultRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [card]);

  return (
    <div>
      <AddressField onResolved={setCard} />

      {card ? (
        <div
          ref={resultRef}
          className="anim-settle mt-6 flex items-stretch gap-5 rounded-xl border border-plume-18 bg-aile p-5 shadow-card"
          style={{ animationDelay: "80ms" }}
        >
          <ParcelSketch polygon={card.parcel_geojson} className="w-28 shrink-0 sm:w-32" />
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="type-data text-[15px] font-[500]">
                {parcelRef(card.section, card.numero)}
              </span>
              <span className="type-data text-[15px] text-plume">
                {frArea(card.contenance_m2)}
              </span>
              <ZoneBadge code={card.zone_code} type={card.zone_type} />
            </div>
            <p className="type-title mt-1.5 truncate text-[17px]">{card.address_label}</p>
            <p className="mt-1 text-[14.5px] leading-snug text-plume">
              {card.determination
                ? card.determination.verdict_fr
                : card.zone_libelle
                  ? `${card.zone_libelle}. La règle exacte dépend de votre projet — décrivez-le au greffier.`
                  : "La règle exacte dépend de votre projet — décrivez-le au greffier."}
            </p>
            <Link
              href="/app"
              className="mt-3 inline-flex items-center gap-1.5 text-[15px] font-[550] text-encre underline decoration-plume-40 underline-offset-4 transition-colors duration-150 hover:decoration-encre"
            >
              Voir ma parcelle sur la carte →
            </Link>
          </div>
        </div>
      ) : (
        <RotatingExample />
      )}
    </div>
  );
}

const EXAMPLES = [
  "Parcelle AB-0123 · 645 m² · zone UC — abri de 12 m² : déclaration préalable (art. R*421-9)",
  "Parcelle BD-0456 · 812 m² · zone UB — extension de 24 m² : déclaration préalable (art. R*421-14)",
];

function RotatingExample() {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setInterval(() => setI((n) => (n + 1) % EXAMPLES.length), 5000);
    return () => clearInterval(t);
  }, []);
  return (
    <p key={i} className="anim-fade type-data mt-5 text-[13px] leading-relaxed text-plume">
      {EXAMPLES[i]}
    </p>
  );
}
