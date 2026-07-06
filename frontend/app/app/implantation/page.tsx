"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type maplibregl from "maplibre-gl";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ParcelCard, PlacementResult } from "@/lib/contract";
import { api } from "@/lib/client";
import { toGrueError } from "@/lib/api";
import { loadSession, updateSession } from "@/lib/session";
import { centroidLonLat, polygonRingLonLat } from "@/lib/geo";
import { frDistance, frNumber } from "@/lib/format";
import { MapCanvas } from "@/components/map/MapCanvas";
import { LiveGeometry, RectangleState, RectangleTool } from "@/components/map/RectangleTool";
import { StatusLine } from "@/components/ui";

/**
 * /app/implantation — drag/rotate the project rectangle; live perpendicular
 * distances; conformity strip. Authoritative geometry: PUT /api/placement.
 */
export default function ImplantationPage() {
  const router = useRouter();
  const [card, setCard] = useState<ParcelCard | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [map, setMap] = useState<maplibregl.Map | null>(null);
  const [rect, setRect] = useState<RectangleState | null>(null);
  const [live, setLive] = useState<LiveGeometry | null>(null);
  const [result, setResult] = useState<PlacementResult | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const settleTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const stored = loadSession();
    if (!stored?.parcel) {
      router.replace("/app");
      return;
    }
    setCard(stored.parcel);
    setSessionId(stored.sessionId);
    setResult(stored.placement);

    const ring = polygonRingLonLat(stored.parcel.parcel_geojson);
    const center = centroidLonLat(ring);
    // Dimensions come from the brief when it has them; 4 × 3 m to start.
    void api.getFields(stored.sessionId).then((out) => {
      const num = (field: string, fallback: number) => {
        const v = out.chips.find((c) => c.field === field)?.value;
        return typeof v === "number" && v > 0 ? v : fallback;
      };
      const prev = stored.placement;
      const anchor = prev
        ? centroidLonLat(polygonRingLonLat(prev.polygon_geojson))
        : center;
      setRect({
        anchor,
        rotationDeg: 0,
        widthM: num("largeur_m", 4),
        lengthM: num("longueur_m", 3),
      });
    });
  }, [router]);

  const settle = useCallback(
    (finalRect: RectangleState) => {
      if (!sessionId) return;
      if (settleTimer.current) clearTimeout(settleTimer.current);
      settleTimer.current = setTimeout(async () => {
        setSaving(true);
        setError(null);
        try {
          const out = await api.putPlacement({
            session_id: sessionId,
            anchor_lat: finalRect.anchor.lat,
            anchor_lon: finalRect.anchor.lon,
            rotation_deg: finalRect.rotationDeg,
            width_m: finalRect.widthM,
            length_m: finalRect.lengthM,
          });
          setResult(out);
          updateSession({ placement: out });
        } catch (err) {
          setError(toGrueError(err).errorFr);
        } finally {
          setSaving(false);
        }
      }, 150);
    },
    [sessionId],
  );

  if (!card || !rect) return null;

  return (
    <main className="h-full">
      <MapCanvas parcelPolygon={card.parcel_geojson} className="h-full" onReady={setMap} />
      {map && (
        <RectangleTool
          map={map}
          parcelPolygon={card.parcel_geojson}
          state={rect}
          onChange={(next) => {
            setRect(next);
            setResult(null);
          }}
          onSettle={settle}
          onLive={setLive}
        />
      )}
      <ControlCard
        rect={rect}
        live={live}
        result={result}
        saving={saving}
        error={error}
        onDims={(widthM, lengthM) => {
          const next = { ...rect, widthM, lengthM };
          setRect(next);
          setResult(null);
          settle(next);
        }}
      />
    </main>
  );
}

function ControlCard({
  rect,
  live,
  result,
  saving,
  error,
  onDims,
}: {
  rect: RectangleState;
  live: LiveGeometry | null;
  result: PlacementResult | null;
  saving: boolean;
  error: string | null;
  onDims: (w: number, l: number) => void;
}) {
  // Conformity strip: backend notes once settled; live planar figure while moving.
  let strip: { tone: "ok" | "issue" | "wait"; text: string };
  if (result) {
    const note = result.conformity_notes_fr[0] ?? "";
    const ok = result.min_boundary_distance_m >= 3;
    strip = {
      tone: ok ? "ok" : "issue",
      text:
        note ||
        `${frDistance(result.min_boundary_distance_m)} de la limite la plus proche`,
    };
  } else if (live && !live.inside) {
    strip = { tone: "issue", text: "Le projet déborde de la parcelle — replacez-le sur votre terrain." };
  } else if (live) {
    const ok = live.minDistanceM >= 3;
    strip = {
      tone: ok ? "ok" : "issue",
      text: `${frDistance(live.minDistanceM)} de la limite — ${ok ? "conforme au retrait de 3 m" : "en deçà du retrait de 3 m (implantation en limite ou retrait ≥ 3 m)"}`,
    };
  } else {
    strip = { tone: "wait", text: "Placez le rectangle sur votre parcelle." };
  }

  return (
    <section
      aria-label="Implantation du projet"
      className="anim-settle absolute inset-x-3 bottom-3 z-20 rounded-xl border border-plume-18 bg-aile p-4 shadow-card sm:inset-x-auto sm:bottom-6 sm:left-6 sm:w-[440px] sm:p-5"
    >
      <div className="flex items-center justify-between gap-3">
        <h1 className="type-title text-[17px]">Implantation</h1>
        <p className="type-data text-[13px] text-plume">
          <DimInput value={rect.widthM} onCommit={(w) => onDims(w, rect.lengthM)} /> ×{" "}
          <DimInput value={rect.lengthM} onCommit={(l) => onDims(rect.widthM, l)} /> m ·{" "}
          {frNumber(Math.round(((rect.rotationDeg % 360) + 360) % 360)) }°
        </p>
      </div>
      <p className="mt-1 text-[13px] leading-snug text-plume">
        Glissez le rectangle ; la poignée ronde le fait pivoter. Les distances aux limites se
        mesurent en continu.
      </p>

      <div
        role="status"
        className={`mt-3 rounded-lg px-3 py-2.5 text-[14px] leading-snug ${
          strip.tone === "ok"
            ? "bg-roseau-12 text-roseau"
            : strip.tone === "issue"
              ? "bg-couronne-08 text-couronne"
              : "bg-plume-08 text-plume"
        }`}
      >
        {saving ? <StatusLine>Calcul des distances (Lambert-93)…</StatusLine> : strip.text}
      </div>
      {result?.conformity_notes_fr.slice(1).map((n) => (
        <p key={n} className="mt-2 text-[12.5px] leading-snug text-plume">
          {n}
        </p>
      ))}
      {error && <p className="mt-2 text-[13px] text-couronne">{error}</p>}

      <div className="mt-4 flex items-center justify-between gap-3">
        <p className="type-data text-[12.5px] text-plume">
          emprise {frNumber(rect.widthM * rect.lengthM)} m²
        </p>
        <Link
          href="/app/dossier"
          className={`inline-flex items-center justify-center rounded-lg px-5 py-2.5 text-[14.5px] font-[550] leading-none transition-colors duration-150 ${
            result
              ? "bg-encre text-aile hover:bg-[#2b2e36]"
              : "pointer-events-none border border-plume-18 text-plume-40"
          }`}
          aria-disabled={!result}
        >
          Assembler le dossier
        </Link>
      </div>
    </section>
  );
}

function DimInput({ value, onCommit }: { value: number; onCommit: (v: number) => void }) {
  const [draft, setDraft] = useState(String(value));
  useEffect(() => setDraft(String(value)), [value]);
  return (
    <input
      value={draft}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={() => {
        const v = Number(draft.replace(",", "."));
        if (!Number.isNaN(v) && v > 0.5 && v < 50) onCommit(v);
        else setDraft(String(value));
      }}
      onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
      inputMode="decimal"
      aria-label="Dimension en mètres"
      className="w-10 rounded border border-plume-18 bg-aile px-1 py-0.5 text-center text-[13px] outline-none focus:border-encre"
    />
  );
}
