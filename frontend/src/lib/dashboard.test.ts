import { describe, expect, it } from "vitest";

import type { Agenda, Movement } from "../api/types";
import { agendaItems, gastoAcumulado, pendientes, quincenaDe, relativo, saludo, urgentes } from "./dashboard";

const occ = (o: Partial<Agenda["quincenas"][0]["ocurrencias"][0]>) => ({
  recurrente_id: 1, nombre: "Renta", tipo: "gasto" as const, original: "2026-12-01", fecha: "2026-12-01",
  numero: 1, total: null, monto: "9500.00", pagado: "0.00", pagado_efectivo: "0.00", con_credito: false,
  movimientos: [], falta: "9500.00", hecho: false, parcial: false, aplazada: false, en_deuda: false, deuda_id: null,
  ...o,
});
const fortnight = (extra: Partial<Agenda["quincenas"][0]>) => ({
  desde: "", hasta: "", ocurrencias: [], programados: [], tarjetas: [], entra: "0", fijos: "0", fijos_efectivo: "0",
  pagado: "0", tarjetas_pendiente: "0", otros: "0", arrastre: "0", queda: "0", ...extra,
});

const agenda: Agenda = {
  mes: "2026-12",
  quincenas: [
    fortnight({
      ocurrencias: [
        occ({}),
        occ({ recurrente_id: 2, nombre: "Nómina", tipo: "ingreso", fecha: "2026-12-15", original: "2026-12-15" }),
        occ({ recurrente_id: 3, nombre: "Gym", fecha: "2026-12-09", original: "2026-12-09", monto: "590", falta: "590" }),
        occ({ recurrente_id: 4, nombre: "Cole", en_deuda: true }),
      ],
    }),
    fortnight({
      tarjetas: [
        { tarjeta_id: 7, nombre: "Nu", clave: "2026-12-28", fecha: "2026-12-28", real: true, monto: "1000", pagado: "0",
          falta: "1000", hecho: false, vencido: false, futuro: false, semanal: false, aplazado_de: null,
          costo_aplazar: "0", opcional: "0" },
      ],
    }),
  ],
} as Agenda;

describe("tablero", () => {
  it("une la agenda ordenada y marca vencidos", () => {
    const items = agendaItems(agenda, "2026-12-08");
    expect(items.map((i) => i.nombre)).toEqual(["Renta", "Gym", "Nómina", "Nu"]);
    expect(items[0]!.vencido).toBe(true);
    expect(items[3]!.quincena).toBe(1);
    expect(pendientes(items).map((i) => i.nombre)).toEqual(["Renta", "Gym", "Nu"]);
    expect(urgentes(items, "2026-12-08")).toBe(2);
  });

  it("acumula el gasto por día", () => {
    const mv = (fecha: string, monto: string, extra: Partial<Movement> = {}) =>
      ({ fecha, monto, tipo: "gasto", programado: false, ...extra }) as Movement;
    const serie = gastoAcumulado(
      [mv("2026-02-01", "100"), mv("2026-02-03", "50"), mv("2026-02-03", "9", { tipo: "pago" }),
       mv("2026-02-05", "7", { programado: true })],
      "2026-02",
    );
    expect(serie).toHaveLength(28);
    expect(serie.slice(0, 4)).toEqual([100, 100, 150, 150]);
    expect(gastoAcumulado([], "2026-02", 3)).toEqual([0, 0, 0]);
  });

  it("textos", () => {
    expect(quincenaDe("2026-12-15")).toBe(0);
    expect(quincenaDe("2026-12-16")).toBe(1);
    expect(saludo(8)).toBe("Buenos días");
    expect(saludo(15)).toBe("Buenas tardes");
    expect(saludo(21)).toBe("Buenas noches");
    expect(relativo("2026-12-10", "2026-12-08")).toBe("en 2 días");
    expect(relativo("2026-12-07", "2026-12-08")).toBe("ayer");
    expect(relativo("2026-12-08", "2026-12-08")).toBe("hoy");
  });
});
