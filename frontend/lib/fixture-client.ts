/**
 * Fixture client (NEXT_PUBLIC_USE_FIXTURES=1): implements GrueApi from
 * contract/fixtures/*.json so every screen is fully demoable without the
 * backend. Fixture JSONs are dynamically imported (code-split away from the
 * live bundle). State is persisted in localStorage.
 *
 * The Change Contract is honoured here too: a fixture agent never overwrites
 * a user-set chip — the attempt becomes a suggestion.
 */

import type {
  ChatTurn,
  Chip,
  ChipValue,
  DossierPayload,
  FieldsOut,
  InstructeurVerdict,
  ParcelCard,
  PhotoAnnotation,
  PhotoMeta,
  PhotoRole,
  PlacementResult,
} from "./contract";
import { GrueApi, GrueApiError, PlacementIn } from "./api";
import {
  boundaryDistances,
  centroidLonLat,
  pointInPolygon,
  polygonRingLonLat,
  projector,
  rectangleCorners,
} from "./geo";

interface SessionFixture {
  session_id: string;
  parcel_card: ParcelCard;
  placement: PlacementResult;
  dossier_payload: DossierPayload;
  instructeur_verdict: InstructeurVerdict;
}

interface ChatTurnsFixture {
  note_fr: string;
  turns: { user_message: string; turn: ChatTurn }[];
}

interface FixtureState {
  which: "lannion" | "epinal";
  turnIndex: number;
  chips: Chip[];
  suggestions: Chip[];
  photos: PhotoMeta[];
  placement: PlacementResult | null;
}

const STATE_KEY = "grue.fixture.v1";
const WAITLIST_KEY = "grue.waitlist.fixture.v1";

let fixtures: {
  lannion: SessionFixture;
  epinal: SessionFixture;
  chatTurns: ChatTurnsFixture;
} | null = null;

async function ensureFixtures() {
  if (fixtures) return fixtures;
  const [lannion, epinal, chatTurns] = await Promise.all([
    import("./fixtures/session_lannion.json"),
    import("./fixtures/session_epinal.json"),
    import("./fixtures/chat_turns.json"),
  ]);
  fixtures = {
    lannion: lannion.default as unknown as SessionFixture,
    epinal: epinal.default as unknown as SessionFixture,
    chatTurns: chatTurns.default as unknown as ChatTurnsFixture,
  };
  return fixtures;
}

function loadState(): FixtureState {
  try {
    const raw = window.localStorage.getItem(STATE_KEY);
    if (raw) return JSON.parse(raw) as FixtureState;
  } catch {
    // corrupt state — start over
  }
  return { which: "lannion", turnIndex: 0, chips: [], suggestions: [], photos: [], placement: null };
}

function saveState(s: FixtureState) {
  try {
    window.localStorage.setItem(STATE_KEY, JSON.stringify(s));
  } catch {
    // quota exceeded (photo data URLs) — drop photo payloads, keep the rest
    const slim = { ...s, photos: s.photos.map((p) => ({ ...p, url: placeholderUrl(p.role) })) };
    window.localStorage.setItem(STATE_KEY, JSON.stringify(slim));
  }
}

function placeholderUrl(role: PhotoRole): string {
  return `/demo/photo-${role}.svg`;
}

/** Small latency so the loading choreography is visible, never fake-slow. */
function wait(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

function normalize(s: string): string {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "");
}

function upsertChip(chips: Chip[], chip: Chip): Chip[] {
  const i = chips.findIndex((c) => c.field === chip.field);
  if (i === -1) return [...chips, chip];
  const next = chips.slice();
  next[i] = chip;
  return next;
}

/** Downscale an uploaded photo to a persistable data URL. */
async function fileToDataUrl(file: File, maxDim = 900): Promise<{ url: string; width: number; height: number }> {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, maxDim / Math.max(bitmap.width, bitmap.height));
  const w = Math.round(bitmap.width * scale);
  const h = Math.round(bitmap.height * scale);
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  canvas.getContext("2d")!.drawImage(bitmap, 0, 0, w, h);
  return { url: canvas.toDataURL("image/jpeg", 0.72), width: bitmap.width, height: bitmap.height };
}

function fxError(errorFr: string, actionFr: string, code = "mode_fixtures"): GrueApiError {
  return new GrueApiError(0, { code, error_fr: errorFr, action_fr: actionFr });
}

export const SHOWCASE_ADDRESSES = [
  "10 Rue de Kérampont 22300 Lannion",
  "8 Rue Aristide Briand 88000 Épinal",
];

export const fixtureClient: GrueApi = {
  async createSession() {
    await wait(150);
    const id = `fx${Math.random().toString(16).slice(2, 12)}`;
    saveState({ which: "lannion", turnIndex: 0, chips: [], suggestions: [], photos: [], placement: null });
    return id;
  },

  async resolve(_session: string, address: string) {
    const fx = await ensureFixtures();
    await wait(600);
    const q = normalize(address);
    let which: "lannion" | "epinal" | null = null;
    if (q.includes("epinal") || q.includes("88000") || q.includes("aristide")) which = "epinal";
    else if (q.includes("lannion") || q.includes("22300") || q.includes("kerampont")) which = "lannion";
    if (!which) {
      throw fxError(
        "Mode démonstration : cette adresse n'est pas dans le jeu de données local.",
        `Essayez « ${SHOWCASE_ADDRESSES[0]} » ou « ${SHOWCASE_ADDRESSES[1]} ».`,
      );
    }
    const state = loadState();
    saveState({ ...state, which });
    const card = { ...fx[which].parcel_card };
    // Once the brief has an archetype, the determination exists (as the
    // backend would compute it on re-resolve).
    if (!card.determination && state.chips.some((c) => c.field === "archetype")) {
      card.determination = fx[which].dossier_payload.determination;
    }
    return card;
  },

  async chat(_sessionId: string, _message: string) {
    const fx = await ensureFixtures();
    await wait(700);
    const state = loadState();
    const scripted = fx.chatTurns.turns[state.turnIndex];
    let turn: ChatTurn;
    if (scripted) {
      turn = { ...scripted.turn };
      state.turnIndex += 1;
    } else {
      turn = {
        session_id: _sessionId,
        reply_fr:
          "Votre brief est complet. Vous pouvez placer le projet sur la parcelle, puis assembler le dossier.",
        chip_updates: [],
        suggestions: [],
        brief_complete: true,
      };
    }
    // Change Contract: agent updates never overwrite user-set chips.
    const applied: Chip[] = [];
    const newSuggestions: Chip[] = [];
    for (const chip of turn.chip_updates) {
      const existing = state.chips.find((c) => c.field === chip.field);
      if (existing && existing.source === "user") {
        newSuggestions.push(chip);
      } else {
        state.chips = upsertChip(state.chips, chip);
        applied.push(chip);
      }
    }
    state.suggestions = [...state.suggestions, ...newSuggestions];
    saveState(state);
    return { ...turn, chip_updates: applied, suggestions: [...turn.suggestions, ...newSuggestions] };
  },

  async getFields() {
    await wait(80);
    const state = loadState();
    return { chips: state.chips, suggestions: state.suggestions };
  },

  async setField(_sessionId: string, field: string, value: ChipValue) {
    await wait(120);
    const state = loadState();
    const existing = state.chips.find((c) => c.field === field);
    const chip: Chip = {
      field,
      label_fr: existing?.label_fr ?? field,
      value,
      unit: existing?.unit ?? null,
      source: "user",
      editable: existing?.editable ?? true,
    };
    state.chips = upsertChip(state.chips, chip);
    saveState(state);
    return { chips: state.chips, suggestions: state.suggestions } satisfies FieldsOut;
  },

  async uploadPhoto(sessionId: string, role: PhotoRole, file: File) {
    await wait(500);
    const state = loadState();
    let url = placeholderUrl(role);
    let width = 1024;
    let height = 768;
    try {
      const converted = await fileToDataUrl(file);
      url = converted.url;
      width = converted.width;
      height = converted.height;
    } catch {
      // unsupported format — keep the labelled placeholder
    }
    const meta: PhotoMeta = {
      id: `fxp${Math.random().toString(16).slice(2, 10)}`,
      session_id: sessionId,
      filename: file.name,
      role,
      quality_note_fr: "Contrôle automatique (sans IA) : netteté et cadrage non vérifiés.",
      materials: [],
      width,
      height,
      url,
      annotation: null,
    };
    state.photos = [...state.photos.filter((p) => p.role !== role), meta];
    saveState(state);
    return meta;
  },

  async annotatePhoto(_sessionId: string, photoId: string, annotation: PhotoAnnotation) {
    await wait(100);
    const state = loadState();
    const photo = state.photos.find((p) => p.id === photoId);
    if (!photo) {
      throw fxError("Photo introuvable dans la session locale.", "Téléversez de nouveau la photo.");
    }
    photo.annotation = annotation;
    saveState(state);
    return photo;
  },

  async putPlacement(input: PlacementIn) {
    const fx = await ensureFixtures();
    await wait(250);
    const state = loadState();
    const card = fx[state.which].parcel_card;
    const ring = polygonRingLonLat(card.parcel_geojson);
    const proj = projector(centroidLonLat(ring));
    const ringXY = ring.map((p) => proj.toXY(p));
    const anchor = proj.toXY({ lon: input.anchor_lon, lat: input.anchor_lat });
    const corners = rectangleCorners(anchor, input.width_m, input.length_m, input.rotation_deg);
    const distances = boundaryDistances(corners, ringXY);
    const minD = distances.length ? distances[0].distanceM : 0;
    const inside = corners.every((c) => pointInPolygon(c, ringXY));
    const round2 = (n: number) => Math.round(n * 100) / 100;
    const notes: string[] = [];
    if (!inside) {
      notes.push("Le rectangle déborde de la parcelle : replacez le projet entièrement sur votre terrain.");
    } else if (minD >= 3) {
      notes.push(
        `Retrait de ${round2(minD).toLocaleString("fr-FR")} m par rapport à la limite séparative la plus proche : conforme au minimum de 3 m de la règle nationale par défaut (prospect_limites_separatives).`,
      );
    } else {
      notes.push(
        `Retrait de ${round2(minD).toLocaleString("fr-FR")} m par rapport à la limite séparative la plus proche : inférieur au minimum de 3 m de la règle nationale par défaut — implantation en limite ou retrait ≥ 3 m (prospect_limites_separatives).`,
      );
    }
    notes.push(
      "Le PLU local peut prévoir d'autres règles de prospect : à confirmer dans le règlement de zone (règle marquée « unverified » au corpus).",
    );
    const closedRing = [...corners, corners[0]].map((c) => {
      const p = proj.toLonLat(c);
      return [p.lon, p.lat];
    });
    const result: PlacementResult = {
      session_id: input.session_id,
      polygon_geojson: { type: "Polygon", coordinates: [closedRing] },
      emprise_m2: round2(input.width_m * input.length_m),
      boundary_distances_m: distances.map((d) => round2(d.distanceM)),
      min_boundary_distance_m: round2(minD),
      conformity_notes_fr: notes,
      rule_ids: ["prospect_limites_separatives"],
    };
    state.placement = result;
    saveState(state);
    // Keep the brief's dimensions in sync, as the backend does.
    for (const [field, value, label, unit] of [
      ["largeur_m", input.width_m, "Largeur", "m"],
      ["longueur_m", input.length_m, "Longueur", "m"],
      ["emprise_m2", result.emprise_m2, "Emprise au sol", "m²"],
    ] as const) {
      if (!state.chips.find((c) => c.field === field && c.source === "user")) {
        state.chips = upsertChip(state.chips, {
          field,
          label_fr: label,
          value,
          unit,
          source: "user",
          editable: true,
        });
      }
    }
    saveState(state);
    return result;
  },

  async getDossier() {
    const fx = await ensureFixtures();
    await wait(900);
    const state = loadState();
    const base = fx[state.which].dossier_payload;
    const payload: DossierPayload = JSON.parse(JSON.stringify(base));
    // Overlay local chip state (Change Contract provenance included).
    for (const chip of state.chips) {
      payload.brief[chip.field] = chip.value;
      payload.field_sources[chip.field] = chip.source;
    }
    // Overlay local placement geometry.
    if (state.placement) {
      payload.computed.boundary_distances_m = state.placement.boundary_distances_m;
      payload.computed.min_boundary_distance_m = state.placement.min_boundary_distance_m;
      payload.computed.emprise_projet_m2 = state.placement.emprise_m2;
    }
    // Overlay local photos; fixture photo URLs point at bundled placeholders.
    if (state.photos.length > 0) {
      payload.photos = state.photos;
      const roles = new Set(state.photos.map((p) => p.role.toUpperCase()));
      for (const piece of payload.pieces) {
        if (["DP6", "DP7", "DP8"].includes(piece.code)) {
          piece.status = roles.has(piece.code) ? "pret" : "manquant";
        }
      }
    } else {
      payload.photos = payload.photos.map((p) => ({ ...p, url: placeholderUrl(p.role) }));
    }
    return payload;
  },

  async runInstructeur() {
    const fx = await ensureFixtures();
    await wait(1400);
    const state = loadState();
    return fx[state.which].instructeur_verdict;
  },

  packetUrl() {
    // No PDF endpoint without the backend: the verdict screen falls back to
    // the print stylesheet of the client-rendered report.
    return null;
  },

  async joinWaitlist(email: string) {
    await wait(400);
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email.trim().toLowerCase())) {
      throw fxError(
        "Adresse e-mail invalide.",
        "Vérifiez le format de l'adresse (nom@domaine.fr).",
        "donnees_invalides",
      );
    }
    let book: { emails: Record<string, number>; next: number };
    try {
      book = JSON.parse(window.localStorage.getItem(WAITLIST_KEY) || "");
    } catch {
      book = { emails: {}, next: 1 };
    }
    const key = email.trim().toLowerCase();
    if (!(key in book.emails)) {
      book.emails[key] = book.next;
      book.next += 1;
      window.localStorage.setItem(WAITLIST_KEY, JSON.stringify(book));
    }
    return { position: book.emails[key] };
  },

  tileUrlTemplate(layer: string) {
    return `/api/tiles/${layer}/{z}/{x}/{y}`;
  },
};
