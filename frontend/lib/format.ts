import type { ChipValue } from "./contract";

/** French number: 8,75 — no trailing zeros beyond what's meaningful. */
export function frNumber(n: number, maxDecimals = 2): string {
  return n.toLocaleString("fr-FR", {
    minimumFractionDigits: 0,
    maximumFractionDigits: maxDecimals,
  });
}

export function frArea(m2: number): string {
  return `${frNumber(m2)} m²`;
}

export function frDistance(m: number): string {
  return `${frNumber(m, 2)} m`;
}

/** Parcel ref as shown everywhere: "AB-0123". */
export function parcelRef(section: string, numero: string): string {
  return `${section}-${numero}`;
}

export function chipValueLabel(value: ChipValue, unit?: string | null): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "oui" : "non";
  if (typeof value === "number") return unit ? `${frNumber(value)} ${unit}` : frNumber(value);
  if (Array.isArray(value)) return value.join(", ");
  return unit ? `${value} ${unit}` : String(value);
}

export function frDateTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
}

export const SOURCE_LABELS_FR: Record<string, string> = {
  user: "vous",
  agent: "greffier",
  vision: "photo",
  ban: "BAN",
  apicarto: "cadastre",
  gpu: "PLU",
};
