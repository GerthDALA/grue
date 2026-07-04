/**
 * Client-side planar geometry for live map feedback (drag preview, distance
 * labels). Authoritative values always come from the backend (PUT
 * /api/placement, Lambert-93/shapely); this module only powers the 60 fps
 * preview and the fixture mode.
 *
 * Local projection: equirectangular around a reference latitude — error is
 * negligible at parcel scale (< 100 m).
 */

export interface XY {
  x: number;
  y: number;
}

export interface LonLat {
  lon: number;
  lat: number;
}

const EARTH_R = 6378137;

export function projector(ref: LonLat) {
  const cosLat = Math.cos((ref.lat * Math.PI) / 180);
  return {
    toXY(p: LonLat): XY {
      return {
        x: ((p.lon - ref.lon) * Math.PI / 180) * EARTH_R * cosLat,
        y: ((p.lat - ref.lat) * Math.PI / 180) * EARTH_R,
      };
    },
    toLonLat(p: XY): LonLat {
      return {
        lon: ref.lon + (p.x / (EARTH_R * cosLat)) * (180 / Math.PI),
        lat: ref.lat + (p.y / EARTH_R) * (180 / Math.PI),
      };
    },
  };
}

export function polygonRingLonLat(polygon: GeoJSON.Polygon): LonLat[] {
  return polygon.coordinates[0].map(([lon, lat]) => ({ lon, lat }));
}

export function centroidLonLat(ring: LonLat[]): LonLat {
  // Skip the closing vertex if the ring is closed.
  const pts =
    ring.length > 1 &&
    ring[0].lon === ring[ring.length - 1].lon &&
    ring[0].lat === ring[ring.length - 1].lat
      ? ring.slice(0, -1)
      : ring;
  const lon = pts.reduce((s, p) => s + p.lon, 0) / pts.length;
  const lat = pts.reduce((s, p) => s + p.lat, 0) / pts.length;
  return { lon, lat };
}

/**
 * Rectangle corners in local meters. rotation_deg is clockwise from north
 * (screen/compass convention — matches the backend, DECISIONS.md #10).
 */
export function rectangleCorners(center: XY, widthM: number, lengthM: number, rotationDeg: number): XY[] {
  const theta = (-rotationDeg * Math.PI) / 180; // clockwise-from-north → CCW math angle
  const cos = Math.cos(theta);
  const sin = Math.sin(theta);
  const hw = widthM / 2;
  const hl = lengthM / 2;
  const local: XY[] = [
    { x: -hw, y: -hl },
    { x: hw, y: -hl },
    { x: hw, y: hl },
    { x: -hw, y: hl },
  ];
  return local.map((p) => ({
    x: center.x + p.x * cos - p.y * sin,
    y: center.y + p.x * sin + p.y * cos,
  }));
}

function sub(a: XY, b: XY): XY {
  return { x: a.x - b.x, y: a.y - b.y };
}

function dot(a: XY, b: XY): number {
  return a.x * b.x + a.y * b.y;
}

function dist(a: XY, b: XY): number {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

/** Closest point to `p` on segment [a, b]. */
export function closestOnSegment(p: XY, a: XY, b: XY): XY {
  const ab = sub(b, a);
  const len2 = dot(ab, ab);
  if (len2 === 0) return a;
  const t = Math.max(0, Math.min(1, dot(sub(p, a), ab) / len2));
  return { x: a.x + ab.x * t, y: a.y + ab.y * t };
}

export interface BoundaryDistance {
  /** Closest point on the project rectangle. */
  from: XY;
  /** Closest point on the parcel boundary segment. */
  to: XY;
  distanceM: number;
  /** Index of the parcel boundary segment. */
  segment: number;
}

/**
 * For each parcel boundary segment, the shortest distance from the rectangle.
 * Sorted nearest first.
 */
export function boundaryDistances(rectCorners: XY[], parcelRing: XY[]): BoundaryDistance[] {
  const out: BoundaryDistance[] = [];
  for (let i = 0; i < parcelRing.length - 1; i++) {
    const a = parcelRing[i];
    const b = parcelRing[i + 1];
    let best: BoundaryDistance | null = null;
    for (let j = 0; j < rectCorners.length; j++) {
      const c = rectCorners[j];
      // corner → boundary segment
      const q = closestOnSegment(c, a, b);
      const d1 = dist(c, q);
      if (!best || d1 < best.distanceM) best = { from: c, to: q, distanceM: d1, segment: i };
      // boundary vertex → rectangle edge
      const c2 = rectCorners[(j + 1) % rectCorners.length];
      for (const v of [a, b]) {
        const r = closestOnSegment(v, c, c2);
        const d2 = dist(v, r);
        if (!best || d2 < best.distanceM) best = { from: r, to: v, distanceM: d2, segment: i };
      }
    }
    if (best) out.push(best);
  }
  return out.sort((p, q) => p.distanceM - q.distanceM);
}

export function pointInPolygon(p: XY, ring: XY[]): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i];
    const b = ring[j];
    if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) {
      inside = !inside;
    }
  }
  return inside;
}

export function ringBounds(ring: LonLat[]): [[number, number], [number, number]] {
  let minLon = Infinity;
  let minLat = Infinity;
  let maxLon = -Infinity;
  let maxLat = -Infinity;
  for (const p of ring) {
    minLon = Math.min(minLon, p.lon);
    minLat = Math.min(minLat, p.lat);
    maxLon = Math.max(maxLon, p.lon);
    maxLat = Math.max(maxLat, p.lat);
  }
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ];
}
