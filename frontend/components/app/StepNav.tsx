"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { CraneMark } from "@/components/CraneMark";
import { clearSession, loadSession } from "@/lib/session";

const STEPS = [
  { href: "/app", label: "Adresse" },
  { href: "/app/projet", label: "Projet" },
  { href: "/app/implantation", label: "Implantation" },
  { href: "/app/dossier", label: "Dossier" },
  { href: "/app/verdict", label: "Verdict" },
];

/** Demo shell top bar: mark, the five steps, restart. */
export function StepNav() {
  const pathname = usePathname();
  const router = useRouter();
  const [hasParcel, setHasParcel] = useState(false);

  useEffect(() => {
    setHasParcel(Boolean(loadSession()?.parcel));
  }, [pathname]);

  return (
    <header className="no-print z-40 flex h-14 items-center justify-between gap-4 border-b border-plume-18 bg-aile px-4 sm:px-6">
      <Link href="/" aria-label="Grue — accueil" className="shrink-0">
        <span className="inline-flex items-center gap-2">
          <CraneMark size={24} className="text-encre" />
          <span className="type-title hidden text-[18px] sm:inline">Grue</span>
        </span>
      </Link>

      <nav aria-label="Étapes du dossier" className="flex min-w-0 items-center gap-1 overflow-x-auto">
        {STEPS.map((step, i) => {
          const active = pathname === step.href;
          const enabled = i === 0 || hasParcel;
          return (
            <span key={step.href} className="flex items-center">
              {i > 0 && <span className="mx-1 text-plume-40">·</span>}
              {enabled ? (
                <Link
                  href={step.href}
                  aria-current={active ? "step" : undefined}
                  className={`whitespace-nowrap rounded px-1.5 py-1 text-[13.5px] transition-colors duration-150 ${
                    active ? "font-[600] text-encre" : "text-plume hover:text-encre"
                  }`}
                >
                  {step.label}
                </Link>
              ) : (
                <span className="whitespace-nowrap px-1.5 py-1 text-[13.5px] text-plume-40">
                  {step.label}
                </span>
              )}
            </span>
          );
        })}
      </nav>

      <button
        type="button"
        onClick={() => {
          clearSession();
          router.push("/app");
          router.refresh();
        }}
        className="shrink-0 cursor-pointer text-[13.5px] text-plume transition-colors duration-150 hover:text-encre"
      >
        Recommencer
      </button>
    </header>
  );
}
