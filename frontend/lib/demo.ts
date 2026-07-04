"use client";

import { api } from "./client";
import { saveSession } from "./session";

/**
 * Demo mode (/app?demo=1 or NEXT_PUBLIC_DEMO=1): preloads the showcase
 * session — address resolved, brief filled, project placed — through the
 * same GrueApi as a real user, so it works identically on fixtures and on
 * the live backend.
 */
export const DEMO_FLAG = process.env.NEXT_PUBLIC_DEMO === "1";

export async function bootstrapDemoSession(): Promise<void> {
  const sessionId = await api.createSession();
  const card = await api.resolve(sessionId, "10 Rue de Kérampont 22300 Lannion");
  const sid = card.session_id ?? sessionId;

  for (const [field, value] of [
    ["archetype", "abri"],
    ["emprise_m2", 12],
    ["largeur_m", 4],
    ["longueur_m", 3],
    ["hauteur_m", 2.4],
    ["materiaux_projet", "bardage bois, toiture bac acier"],
    ["couleur_projet", "gris anthracite"],
  ] as const) {
    await api.setField(sid, field, value);
  }

  // Re-resolve now that the brief exists: the determination is computed.
  const resolved = await api.resolve(sid, "10 Rue de Kérampont 22300 Lannion");

  const placement = await api.putPlacement({
    session_id: sid,
    anchor_lat: card.lat,
    anchor_lon: card.lon,
    rotation_deg: -12,
    width_m: 4,
    length_m: 3,
  });

  saveSession({
    sessionId: sid,
    address: resolved.address_label,
    parcel: resolved,
    placement,
    briefComplete: true,
  });
}
