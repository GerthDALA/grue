/**
 * Frozen contract (§7) — TypeScript mirror of `backend/grue/contract.py`.
 * `backend/contract/schema.json` is the arbiter: field names and enums must
 * match byte for byte. Do not edit unilaterally.
 */

export type Source = "user" | "agent" | "vision" | "ban" | "apicarto" | "gpu";
export type ZoneType = "U" | "AU" | "A" | "N" | "unknown";
export type Archetype = "abri" | "piscine" | "extension" | "cloture" | "facade";
export type Verdict = "NONE" | "DP" | "DP_RECOMMANDEE" | "PC" | "DECLINE";
export type ChipValue = string | number | boolean | null | string[];

export interface Determination {
  verdict: Verdict;
  verdict_fr: string;
  matched_rule_ids: string[];
  confidence: "verified" | "unverified";
  notes_fr: string[];
}

export interface ParcelCard {
  session_id: string;
  address_label: string;
  citycode: string;
  commune: string;
  postcode: string;
  lat: number;
  lon: number;
  parcel_id: string;
  section: string;
  numero: string;
  contenance_m2: number;
  parcel_geojson: GeoJSON.Polygon;
  zone_code: string | null;
  zone_type: ZoneType;
  zone_libelle: string | null;
  partition: string | null;
  is_plu: boolean;
  protected_area: boolean;
  determination: Determination | null;
  synthetic: boolean;
  field_sources: Record<string, Source>;
}

export interface Chip {
  field: string;
  label_fr: string;
  value: ChipValue;
  unit: string | null;
  source: Source;
  editable: boolean;
}

export interface ChatTurn {
  session_id: string;
  reply_fr: string;
  chip_updates: Chip[];
  suggestions: Chip[];
  brief_complete: boolean;
}

export type PhotoRole = "dp6" | "dp7" | "dp8" | "autre";

export interface PhotoAnnotation {
  x: number;
  y: number;
  label_fr: string;
}

export interface PhotoMeta {
  id: string;
  session_id: string;
  filename: string;
  role: PhotoRole;
  quality_note_fr: string;
  materials: string[];
  width: number;
  height: number;
  url: string;
  annotation: PhotoAnnotation | null;
}

export interface PlacementResult {
  session_id: string;
  polygon_geojson: GeoJSON.Polygon;
  emprise_m2: number;
  boundary_distances_m: number[];
  min_boundary_distance_m: number;
  conformity_notes_fr: string[];
  rule_ids: string[];
}

export type PieceCode = "DP1" | "DP2" | "DP3" | "DP4" | "DP5" | "DP6" | "DP7" | "DP8";
export type PieceStatus = "pret" | "bientot" | "manquant";

export interface PlanPiece {
  code: PieceCode;
  title_fr: string;
  status: PieceStatus;
  svg: string | null;
  generated_at: string | null;
}

export interface CerfaField {
  cerfa_ref: string;
  label_fr: string;
  value: ChipValue;
  computed: boolean;
}

export interface ComputedValues {
  emprise_projet_m2: number | null;
  surface_plancher_creee_m2: number | null;
  surface_existante_m2: number | null;
  surface_totale_apres_m2: number | null;
  boundary_distances_m: number[];
  min_boundary_distance_m: number | null;
}

export interface CoherenceDiff {
  field: string;
  cerfa_value: ChipValue;
  plan_value: ChipValue;
  delta: number | null;
  message_fr: string;
}

export interface DossierPayload {
  session_id: string;
  generated_at: string;
  parcel: ParcelCard;
  brief: Record<string, ChipValue>;
  field_sources: Record<string, Source>;
  archetype: Archetype | null;
  determination: Determination | null;
  cerfa: CerfaField[];
  notice_fr: string;
  notice_source: "agent" | "template";
  pieces: PlanPiece[];
  photos: PhotoMeta[];
  computed: ComputedValues;
  coherence: CoherenceDiff[];
}

export type IssueSeverity = "bloquant" | "majeur" | "mineur";

export interface InstructeurIssue {
  id: string;
  severity: IssueSeverity;
  piece: string | null;
  message_fr: string;
  suggestion_fr: string | null;
}

export interface InstructeurVerdict {
  session_id: string;
  score: number;
  decision: "favorable" | "favorable_avec_reserves" | "incomplet";
  issues: InstructeurIssue[];
  letter_fr: string;
  checked_at: string;
  generated_by: "agent" | "precheck";
}

/** French error payload — rendered verbatim by the frontend. */
export interface GrueErrorPayload {
  code: string;
  error_fr: string;
  action_fr: string;
}

/** PUT/GET /api/fields (documented contract addition). */
export interface FieldsOut {
  chips: Chip[];
  suggestions: Chip[];
}

export interface WaitlistOut {
  position: number;
}
