"use client";

import { useMemo } from "react";
import { centroidLonLat, polygonRingLonLat, projector } from "@/lib/geo";

/**
 * The parcel polygon as a plain SVG sketch — used where the full map would be
 * noise (landing resolve moment, report). The outline draws itself (~600 ms)
 * via the pathLength=1 dash trick; `prefers-reduced-motion` collapses it.
 */
export function ParcelSketch({
  polygon,
  className,
  stroke = "var(--encre)",
  animate = true,
}: {
  polygon: GeoJSON.Polygon;
  className?: string;
  stroke?: string;
  animate?: boolean;
}) {
  const d = useMemo(() => {
    const ring = polygonRingLonLat(polygon);
    const proj = projector(centroidLonLat(ring));
    const pts = ring.map((p) => proj.toXY(p));
    const xs = pts.map((p) => p.x);
    const ys = pts.map((p) => p.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const span = Math.max(maxX - minX, maxY - minY) || 1;
    const pad = 12;
    const scale = (100 - 2 * pad) / span;
    // y flipped: north up.
    const path = pts
      .map((p, i) => {
        const x = pad + (p.x - minX) * scale + (100 - 2 * pad - (maxX - minX) * scale) / 2;
        const y = pad + (maxY - p.y) * scale + (100 - 2 * pad - (maxY - minY) * scale) / 2;
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
      })
      .join(" ");
    return `${path} Z`;
  }, [polygon]);

  return (
    <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
      <path d={d} fill="var(--plume-18)" stroke="none" />
      <path
        d={d}
        fill="none"
        stroke={stroke}
        strokeWidth="1.6"
        strokeLinejoin="round"
        pathLength={1}
        className={animate ? "anim-draw" : undefined}
      />
    </svg>
  );
}
