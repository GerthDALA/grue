import type {
  ChatTurn,
  ChipValue,
  DossierPayload,
  FieldsOut,
  InstructeurVerdict,
  ParcelCard,
  PhotoAnnotation,
  PhotoMeta,
  PhotoRole,
  PlacementResult,
  WaitlistOut,
} from "./contract";
import { GrueApi, GrueApiError, PlacementIn } from "./api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new GrueApiError(0, {
      code: "reseau",
      error_fr: "Le serveur Grue est injoignable.",
      action_fr: "Vérifiez que le backend tourne (make dev), puis réessayez.",
    });
  }
  if (!res.ok) {
    let payload = {};
    try {
      payload = await res.json();
    } catch {
      // non-JSON error body — keep defaults
    }
    throw new GrueApiError(res.status, payload);
  }
  return (await res.json()) as T;
}

function json(body: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  };
}

export const httpClient: GrueApi = {
  async createSession() {
    const out = await request<{ session_id: string }>("/api/session", { method: "POST" });
    return out.session_id;
  },

  resolve(session: string, address: string) {
    const q = new URLSearchParams({ session, address });
    return request<ParcelCard>(`/api/resolve?${q}`);
  },

  chat(sessionId: string, message: string) {
    return request<ChatTurn>("/api/chat", json({ session_id: sessionId, message }));
  },

  getFields(session: string) {
    return request<FieldsOut>(`/api/fields?${new URLSearchParams({ session })}`);
  },

  setField(sessionId: string, field: string, value: ChipValue) {
    return request<FieldsOut>("/api/fields", {
      ...json({ session_id: sessionId, field, value }),
      method: "PUT",
    });
  },

  async uploadPhoto(sessionId: string, role: PhotoRole, file: File) {
    const form = new FormData();
    form.append("session_id", sessionId);
    form.append("role", role);
    form.append("file", file);
    return request<PhotoMeta>("/api/photos", { method: "POST", body: form });
  },

  annotatePhoto(sessionId: string, photoId: string, annotation: PhotoAnnotation) {
    return request<PhotoMeta>(`/api/photos/${photoId}/annotation`, {
      ...json({ session_id: sessionId, ...annotation }),
      method: "PUT",
    });
  },

  putPlacement(input: PlacementIn) {
    return request<PlacementResult>("/api/placement", { ...json(input), method: "PUT" });
  },

  getDossier(session: string) {
    return request<DossierPayload>(`/api/dossier?${new URLSearchParams({ session })}`);
  },

  runInstructeur(sessionId: string) {
    return request<InstructeurVerdict>("/api/instructeur", json({ session_id: sessionId }));
  },

  packetUrl(session: string) {
    return `/api/packet.pdf?${new URLSearchParams({ session })}`;
  },

  joinWaitlist(email: string, projectType: string, commune?: string) {
    return request<WaitlistOut>(
      "/api/waitlist",
      json({ email, project_type: projectType, commune: commune || null }),
    );
  },

  tileUrlTemplate(layer: string) {
    return `/api/tiles/${layer}/{z}/{x}/{y}`;
  },
};
