"use client";

import maplibregl from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/client";
import { polygonRingLonLat, ringBounds } from "@/lib/geo";

/**
 * Full-bleed MapLibre canvas on IGN orthophotos, served through the backend
 * tile proxy — the frontend never calls IGN directly. The parcel is a native
 * fill (plume 18 %) + the active outline in couronne 2 px; the initial
 * outline draw (~600 ms) is an SVG overlay that hands off to the native layer.
 */
export function MapCanvas({
  parcelPolygon,
  onReady,
  className,
  interactive = true,
}: {
  parcelPolygon: GeoJSON.Polygon;
  onReady?: (map: maplibregl.Map) => void;
  className?: string;
  interactive?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const overlayRef = useRef<SVGSVGElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [drawing, setDrawing] = useState(true);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const ring = polygonRingLonLat(parcelPolygon);
    const bounds = ringBounds(ring);

    const map = new maplibregl.Map({
      container,
      attributionControl: false,
      interactive,
      style: {
        version: 8,
        sources: {
          ortho: {
            type: "raster",
            tiles: [api.tileUrlTemplate("ortho")],
            tileSize: 256,
            minzoom: 5,
            // z18 is the deepest level the offline demo cache seeds; deeper
            // views overzoom it instead of requesting (and missing) z19+.
            maxzoom: 18,
          },
        },
        layers: [
          // Quiet ground when a tile is missing (offline demo cache).
          { id: "bg", type: "background", paint: { "background-color": "#dcdedb" } },
          { id: "ortho", type: "raster", source: "ortho", paint: { "raster-opacity": 0.92 } },
        ],
      },
      center: [(bounds[0][0] + bounds[1][0]) / 2, (bounds[0][1] + bounds[1][1]) / 2],
      zoom: 17.5,
      minZoom: 17,
      maxZoom: 19.2,
    });
    mapRef.current = map;

    const camera = map.cameraForBounds(new maplibregl.LngLatBounds(bounds[0], bounds[1]), {
      padding: { top: 90, bottom: 220, left: 60, right: 60 },
      maxZoom: 18.5,
    });
    if (camera) map.jumpTo(camera);

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const addParcelLayers = () => {
      if (map.getSource("parcel")) return;
      map.addSource("parcel", {
        type: "geojson",
        data: { type: "Feature", geometry: parcelPolygon, properties: {} },
      });
      map.addLayer({
        id: "parcel-fill",
        type: "fill",
        source: "parcel",
        paint: { "fill-color": "#6B7684", "fill-opacity": 0.18 },
      });
      map.addLayer({
        id: "parcel-line",
        type: "line",
        source: "parcel",
        paint: { "line-color": "#BE2D2A", "line-width": 2 },
      });
    };

    const runDrawOverlay = () => {
      const svg = overlayRef.current;
      if (!svg || reduceMotion) {
        addParcelLayers();
        setDrawing(false);
        return;
      }
      const w = container.clientWidth;
      const h = container.clientHeight;
      svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
      const d =
        ring
          .map((p, i) => {
            const pt = map.project([p.lon, p.lat]);
            return `${i === 0 ? "M" : "L"}${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`;
          })
          .join(" ") + " Z";
      const path = svg.querySelector("path");
      path?.setAttribute("d", d);
      // Hand off to native layers once the stroke has drawn itself.
      window.setTimeout(() => {
        addParcelLayers();
        setDrawing(false);
      }, 650);
      // If the user moves the camera mid-draw, hand off immediately.
      map.once("movestart", () => {
        addParcelLayers();
        setDrawing(false);
      });
    };

    map.on("load", runDrawOverlay);

    onReady?.(map);

    return () => {
      mapRef.current = null;
      map.remove();
    };
    // The parcel polygon is stable for a session; the map is rebuilt if it changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [parcelPolygon, interactive]);

  return (
    <div className={`relative ${className ?? ""}`}>
      {/* maplibre-gl.css forces position:relative on the container — size it explicitly */}
      <div ref={containerRef} className="h-full w-full" aria-label="Carte de votre parcelle" />
      {drawing && (
        <svg ref={overlayRef} className="pointer-events-none absolute inset-0 h-full w-full">
          <path
            fill="none"
            stroke="#BE2D2A"
            strokeWidth="2"
            strokeLinejoin="round"
            pathLength={1}
            className="anim-draw"
          />
        </svg>
      )}
      <p className="type-data absolute bottom-1 right-2 z-10 text-[10px] text-aile/90 drop-shadow-[0_1px_1px_rgb(0_0_0/0.5)]">
        © IGN — Géoplateforme
      </p>
    </div>
  );
}
