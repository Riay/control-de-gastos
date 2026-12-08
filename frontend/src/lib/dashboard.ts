/** Cálculos del tablero (Resumen y vista de tablero de la Agenda). Funciones puras. */
import type { Agenda, Movement } from "../api/types";
import { addDays, toNumber } from "./format";

export type Pendiente = {
  key: string;
  tipo: "fijo" | "tarjeta" | "ingreso";
  nombre: string;
  fecha: string;
  monto: number;
  pagado: number;
  falta: number;
  hecho: boolean;
  vencido: boolean;
  quincena: 0 | 1;
};

/** Todo lo de la agenda del mes como una sola lista ordenada por fecha (gastos, tarjetas e ingresos). */
export function agendaItems(agenda: Agenda, hoy: string): Pendiente[] {
  const items: Pendiente[] = [];
  agenda.quincenas.forEach((q, i) => {
    const quincena = i as 0 | 1;
    for (const o of q.ocurrencias) {
      if (o.en_deuda) continue;
      items.push({
        key: `f-${o.recurrente_id}-${o.original}`,
        tipo: o.tipo === "ingreso" ? "ingreso" : "fijo",
        nombre: o.total ? `${o.nombre} ${o.numero}/${o.total}` : o.nombre,
        fecha: o.fecha,
        monto: toNumber(o.monto),
        pagado: toNumber(o.pagado),
        falta: toNumber(o.falta),
        hecho: o.hecho,
        vencido: !o.hecho && o.fecha < hoy,
        quincena,
      });
    }
    for (const t of q.tarjetas) {
      items.push({
        key: `t-${t.tarjeta_id}-${t.clave}`,
        tipo: "tarjeta",
        nombre: t.nombre,
        fecha: t.fecha,
        monto: toNumber(t.monto),
        pagado: toNumber(t.pagado),
        falta: toNumber(t.falta),
        hecho: t.hecho,
        vencido: t.vencido || (!t.hecho && t.fecha < hoy),
        quincena,
      });
    }
  });
  return items.sort((a, b) => a.fecha.localeCompare(b.fecha) || a.nombre.localeCompare(b.nombre));
}

/** Pagos que faltan (sin ingresos), del más urgente al menos. */
export const pendientes = (items: Pendiente[]) => items.filter((i) => i.tipo !== "ingreso" && !i.hecho && i.falta > 0);

/** Cuántos pagos vencen de hoy a `dias` días (incluye los ya vencidos). */
export const urgentes = (items: Pendiente[], hoy: string, dias = 2) =>
  pendientes(items).filter((i) => i.fecha <= addDays(hoy, dias)).length;

/** Quincena en curso: 0 si hoy es día 1–15, 1 si es 16 en adelante. */
export const quincenaDe = (hoy: string): 0 | 1 => (Number(hoy.slice(8, 10)) <= 15 ? 0 : 1);

/** Gasto acumulado por día del mes (1..días). No cuenta programados ni pagos a tarjeta. */
export function gastoAcumulado(movs: Movement[], mes: string, hastaDia?: number): number[] {
  const [y, m] = mes.split("-").map(Number);
  const dias = new Date(y!, m!, 0).getDate();
  const porDia = new Array<number>(dias).fill(0);
  for (const mv of movs) {
    if (mv.tipo !== "gasto" || mv.programado || !mv.fecha.startsWith(mes)) continue;
    porDia[Number(mv.fecha.slice(8, 10)) - 1]! += toNumber(mv.monto);
  }
  let acc = 0;
  const serie = porDia.map((v) => (acc += v));
  return hastaDia ? serie.slice(0, hastaDia) : serie;
}

export function saludo(hora: number): string {
  if (hora < 12) return "Buenos días";
  if (hora < 19) return "Buenas tardes";
  return "Buenas noches";
}

/** "hoy", "mañana", "en 3 días", "hace 2 días". */
export function relativo(fecha: string, hoy: string): string {
  const d = Math.round((Date.parse(fecha) - Date.parse(hoy)) / 86_400_000);
  if (d === 0) return "hoy";
  if (d === 1) return "mañana";
  if (d === -1) return "ayer";
  return d > 0 ? `en ${d} días` : `hace ${-d} días`;
}
