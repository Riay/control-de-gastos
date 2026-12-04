const MXN = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN" });
const MXN0 = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN", maximumFractionDigits: 0 });
const SHORT = new Intl.DateTimeFormat("es-MX", { day: "numeric", month: "short" });
const MONTH_ONLY = new Intl.DateTimeFormat("es-MX", { month: "long" });
const MONTH = new Intl.DateTimeFormat("es-MX", { month: "long", year: "numeric" });

export const toNumber = (v: string | number | null | undefined): number => (v == null || v === "" ? 0 : Number(v));

export const money = (v: string | number | null | undefined) => MXN.format(toNumber(v));
export const money0 = (v: string | number | null | undefined) => MXN0.format(toNumber(v));

/** "2026-12-06" → "6 dic". Se parsea como fecha local para evitar el corrimiento por zona horaria. */
export function shortDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return SHORT.format(new Date(y!, m! - 1, d!)).replace(".", "");
}

export function monthLabel(mes: string): string {
  const [y, m] = mes.split("-").map(Number);
  const s = MONTH.format(new Date(y!, m! - 1, 1));
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function currentMonth(d = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export function shiftMonth(mes: string, delta: number): string {
  const [y, m] = mes.split("-").map(Number);
  return currentMonth(new Date(y!, m! - 1 + delta, 1));
}

export function todayIso(d = new Date()): string {
  return `${currentMonth(d)}-${String(d.getDate()).padStart(2, "0")}`;
}

/** "2026-12-16" → "diciembre". */
export function monthName(iso: string): string {
  const [y, m] = iso.split("-").map(Number);
  return MONTH_ONLY.format(new Date(y!, m! - 1, 1));
}

export function addDays(iso: string, n: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  return todayIso(new Date(y!, m! - 1, d! + n));
}
