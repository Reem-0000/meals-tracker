export function toIsoDate(d: Date): string {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function todayIso(): string {
  return toIsoDate(new Date());
}

export function nowLocalHHMM(): string {
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, "0");
  const mm = String(now.getMinutes()).padStart(2, "0");
  return `${hh}:${mm}`;
}

export function formatDatePill(isoDate: string): string {
  const today = todayIso();
  if (isoDate === today) return "Today";

  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  if (isoDate === toIsoDate(yesterday)) return "Yesterday";

  const [y, m, d] = isoDate.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  return dt.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
}

const KG_TO_LB = 2.2046226218;

export function displayWeight(kg: number, unitSystem: "metric" | "imperial"): number {
  return unitSystem === "imperial" ? Math.round(kg * KG_TO_LB * 10) / 10 : Math.round(kg * 10) / 10;
}

export function toKg(value: number, unitSystem: "metric" | "imperial"): number {
  return unitSystem === "imperial" ? Math.round((value / KG_TO_LB) * 100) / 100 : value;
}

export function weightUnitLabel(unitSystem: "metric" | "imperial"): string {
  return unitSystem === "imperial" ? "lb" : "kg";
}
