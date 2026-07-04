import type {
  ChatTurn,
  ChipValue,
  DossierPayload,
  FieldsOut,
  GrueErrorPayload,
  InstructeurVerdict,
  ParcelCard,
  PhotoAnnotation,
  PhotoMeta,
  PhotoRole,
  PlacementResult,
  WaitlistOut,
} from "./contract";

export interface PlacementIn {
  session_id: string;
  anchor_lat: number;
  anchor_lon: number;
  rotation_deg: number;
  width_m: number;
  length_m: number;
}

/**
 * The one client interface both surfaces consume. Two implementations:
 * the live backend (same-origin /api/*, proxied by next.config.ts) and the
 * fixture client (NEXT_PUBLIC_USE_FIXTURES=1 — every screen fully demoable
 * on contract/fixtures alone).
 */
export interface GrueApi {
  createSession(): Promise<string>;
  resolve(session: string, address: string): Promise<ParcelCard>;
  chat(sessionId: string, message: string): Promise<ChatTurn>;
  getFields(session: string): Promise<FieldsOut>;
  setField(sessionId: string, field: string, value: ChipValue): Promise<FieldsOut>;
  uploadPhoto(sessionId: string, role: PhotoRole, file: File): Promise<PhotoMeta>;
  annotatePhoto(sessionId: string, photoId: string, annotation: PhotoAnnotation): Promise<PhotoMeta>;
  putPlacement(input: PlacementIn): Promise<PlacementResult>;
  getDossier(session: string): Promise<DossierPayload>;
  runInstructeur(sessionId: string): Promise<InstructeurVerdict>;
  /** null when no PDF endpoint is available (fixture mode → print fallback). */
  packetUrl(session: string): string | null;
  joinWaitlist(email: string, projectType: string, commune?: string): Promise<WaitlistOut>;
  /** MapLibre raster tile URL template for a layer ("ortho" | "plan"). */
  tileUrlTemplate(layer: string): string;
}

/** Error carrying the backend's French payload — rendered verbatim. */
export class GrueApiError extends Error {
  code: string;
  errorFr: string;
  actionFr: string;
  status: number;

  constructor(status: number, payload: Partial<GrueErrorPayload>) {
    super(payload.error_fr ?? "Erreur inattendue.");
    this.status = status;
    this.code = payload.code ?? "erreur_interne";
    this.errorFr = payload.error_fr ?? "Le service n'a pas répondu correctement.";
    this.actionFr = payload.action_fr ?? "Réessayez dans un instant.";
  }
}

export function toGrueError(err: unknown): GrueApiError {
  if (err instanceof GrueApiError) return err;
  return new GrueApiError(0, {
    code: "reseau",
    error_fr: "Le serveur Grue est injoignable.",
    action_fr: "Vérifiez que le backend tourne, puis réessayez.",
  });
}

export const USE_FIXTURES = process.env.NEXT_PUBLIC_USE_FIXTURES === "1";
