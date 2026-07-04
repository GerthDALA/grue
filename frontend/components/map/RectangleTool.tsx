"use client";

import type maplibregl from "maplibre-gl";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  BoundaryDistance,
  LonLat,
  boundaryDistances,
  centroidLonLat,
  pointInPolygon,
  polygonRingLonLat,
  projector,
  rectangleCorners,
} from "@/lib/geo";
import { frDistance } from "@/lib/format";

export interface RectangleState {
  anchor: LonLat;
  rotationDeg: number;
  widthM: number;
  lengthM: number;
}

export interface LiveGeometry {
  minDistanceM: number;
  inside: boolean;
}

/**
 * The project rectangle on the parcel: drag to move, handle to rotate.
 * Distances to the nearest boundaries update live at pointer rate (planar
 * math in lib/geo); the authoritative figures come from PUT /api/placement
 * on release (onSettle).
 */
export function RectangleTool({
  map,
  parcelPolygon,
  state,
  onChange,
  onSettle,
  onLive,
}: {
  map: maplibregl.Map;
  parcelPolygon: GeoJSON.Polygon;
  state: RectangleState;
  onChange: (next: RectangleState) => void;
  onSettle: (final: RectangleState) => void;
  onLive: (live: LiveGeometry) => void;
}) {
  const [, setTick] = useState(0);
  const dragRef = useRef<{
    mode: "move" | "rotate";
    startX: number;
    startY: number;
    startAnchor: LonLat;
    startRotation: number;
  } | null>(null);

  // Re-render the overlay while the camera moves.
  useEffect(() => {
    const bump = () => setTick((t) => t + 1);
    map.on("move", bump);
    return () => {
      map.off("move", bump);
    };
  }, [map]);

  const ring = polygonRingLonLat(parcelPolygon);
  const proj = projector(centroidLonLat(ring));
  const ringXY = ring.map((p) => proj.toXY(p));
  const anchorXY = proj.toXY(state.anchor);
  const corners = rectangleCorners(anchorXY, state.widthM, state.lengthM, state.rotationDeg);
  const cornersPx = corners.map((c) => {
    const ll = proj.toLonLat(c);
    return map.project([ll.lon, ll.lat]);
  });
  const anchorPx = map.project([state.anchor.lon, state.anchor.lat]);

  const distances = boundaryDistances(corners, ringXY).slice(0, 3);
  const inside = corners.every((c) => pointInPolygon(c, ringXY));
  const minDistanceM = distances.length ? distances[0].distanceM : 0;

  const liveRef = useRef(onLive);
  liveRef.current = onLive;
  useEffect(() => {
    liveRef.current({ minDistanceM, inside });
  }, [minDistanceM, inside]);

  // Rotation handle: 24 px beyond the top edge midpoint.
  const topMid = {
    x: (cornersPx[0].x + cornersPx[1].x) / 2,
    y: (cornersPx[0].y + cornersPx[1].y) / 2,
  };
  const dirX = topMid.x - anchorPx.x;
  const dirY = topMid.y - anchorPx.y;
  const dirLen = Math.hypot(dirX, dirY) || 1;
  const handle = { x: topMid.x + (dirX / dirLen) * 26, y: topMid.y + (dirY / dirLen) * 26 };

  const onPointerDown = useCallback(
    (mode: "move" | "rotate") => (e: React.PointerEvent<SVGElement>) => {
      e.preventDefault();
      (e.target as SVGElement).setPointerCapture(e.pointerId);
      dragRef.current = {
        mode,
        startX: e.clientX,
        startY: e.clientY,
        startAnchor: state.anchor,
        startRotation: state.rotationDeg,
      };
    },
    [state.anchor, state.rotationDeg],
  );

  function onPointerMove(e: React.PointerEvent<SVGElement>) {
    const drag = dragRef.current;
    if (!drag) return;
    if (drag.mode === "move") {
      const startPx = map.project([drag.startAnchor.lon, drag.startAnchor.lat]);
      const next = map.unproject([
        startPx.x + (e.clientX - drag.startX),
        startPx.y + (e.clientY - drag.startY),
      ]);
      onChange({ ...state, anchor: { lon: next.lng, lat: next.lat } });
    } else {
      const rect = (e.currentTarget.ownerSVGElement ?? e.currentTarget).getBoundingClientRect();
      const px = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      const angle = (Math.atan2(px.x - anchorPx.x, -(px.y - anchorPx.y)) * 180) / Math.PI;
      onChange({ ...state, rotationDeg: Math.round(angle * 10) / 10 });
    }
  }

  function onPointerUp() {
    if (!dragRef.current) return;
    dragRef.current = null;
    onSettle(state);
  }

  const rectPath =
    cornersPx.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ") +
    " Z";

  return (
    <svg className="pointer-events-none absolute inset-0 z-10 h-full w-full touch-none select-none">
      {/* distance guides to the nearest boundaries */}
      {distances.map((d, i) => (
        <DistanceGuide key={i} d={d} proj={proj} map={map} highlight={i === 0} />
      ))}

      {/* the project rectangle */}
      <path
        d={rectPath}
        fill="rgb(22 24 29 / 14%)"
        stroke="var(--encre)"
        strokeWidth="2"
        strokeLinejoin="round"
        className="pointer-events-auto cursor-move"
        onPointerDown={onPointerDown("move")}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        role="application"
        aria-label="Rectangle du projet — glissez pour déplacer"
      />

      {/* rotation handle */}
      <line
        x1={topMid.x}
        y1={topMid.y}
        x2={handle.x}
        y2={handle.y}
        stroke="var(--encre)"
        strokeWidth="1.5"
      />
      <circle
        cx={handle.x}
        cy={handle.y}
        r="9"
        fill="var(--aile)"
        stroke="var(--encre)"
        strokeWidth="2"
        className="pointer-events-auto cursor-grab active:cursor-grabbing"
        onPointerDown={onPointerDown("rotate")}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        role="slider"
        aria-label="Orientation du projet"
        aria-valuenow={Math.round(state.rotationDeg)}
        aria-valuemin={-180}
        aria-valuemax={180}
      />
    </svg>
  );
}

function DistanceGuide({
  d,
  proj,
  map,
  highlight,
}: {
  d: BoundaryDistance;
  proj: ReturnType<typeof projector>;
  map: maplibregl.Map;
  highlight: boolean;
}) {
  const fromLL = proj.toLonLat(d.from);
  const toLL = proj.toLonLat(d.to);
  const a = map.project([fromLL.lon, fromLL.lat]);
  const b = map.project([toLL.lon, toLL.lat]);
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  const label = frDistance(d.distanceM);
  const w = label.length * 7.6 + 12;
  return (
    <g aria-hidden="true">
      <line
        x1={a.x}
        y1={a.y}
        x2={b.x}
        y2={b.y}
        stroke={highlight ? "var(--encre)" : "var(--plume)"}
        strokeWidth="1.5"
        strokeDasharray="4 4"
      />
      <rect
        x={mid.x - w / 2}
        y={mid.y - 11}
        width={w}
        height={22}
        rx="5"
        fill="var(--aile)"
        stroke="var(--plume-40)"
      />
      <text
        x={mid.x}
        y={mid.y + 4.5}
        textAnchor="middle"
        style={{ font: "500 12.5px var(--font-data), monospace", fill: "var(--encre)" }}
      >
        {label}
      </text>
    </g>
  );
}
