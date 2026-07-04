"use client";

import type { ParcelCard, PhotoMeta, PlacementResult } from "./contract";

/** One project per browser session (brief §5). */
export interface StoredSession {
  sessionId: string;
  address: string | null;
  parcel: ParcelCard | null;
  placement: PlacementResult | null;
  briefComplete: boolean;
  /** Uploaded photo metadata (fixture-mode data URLs are trimmed on quota). */
  photos?: PhotoMeta[];
}

const KEY = "grue.session.v1";

export function loadSession(): StoredSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as StoredSession) : null;
  } catch {
    return null;
  }
}

export function saveSession(s: StoredSession): void {
  window.localStorage.setItem(KEY, JSON.stringify(s));
}

export function updateSession(patch: Partial<StoredSession>): StoredSession | null {
  const current = loadSession();
  if (!current) return null;
  const next = { ...current, ...patch };
  saveSession(next);
  return next;
}

export function clearSession(): void {
  window.localStorage.removeItem(KEY);
  window.localStorage.removeItem("grue.fixture.v1");
}
