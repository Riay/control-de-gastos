import { useState } from "react";

import { useCards, useCategories, useDeleteRecurring, useRecurring, useSaveRecurring } from "../../api/hooks";
import type { Card, Category, Frequency, Recurring } from "../../api/types";
import { Field, MedioSelect, MoneyInput } from "../../components/fields";
import { Modal } from "../../components/Modal";
import { State } from "../../components/State";
import { money, shortDate, todayIso } from "../../lib/format";

const FREQ: [Frequency, string][] = [
  ["mensual", "Cada mes"],
  ["quincenal", "Cada quincena (2 días del mes)"],
  ["semanal", "Cada semana"],
  ["catorcenal", "Cada 14 días"],
  ["bimestral", "Cada 2 meses"],
  ["anual", "Cada año"],
  ["unica", "Una sola vez (pago programado)"],
];

function when(r: Recurring): string {
  switch (r.frecuencia) {
    case "unica":
      return r.fecha_unica ? `El ${shortDate(r.fecha_unica)}` : "Sin fecha";
    case "quincenal":
      return `Días ${r.dia ?? 15} y ${r.dia2 ?? 30}`;
    case "semanal":
    case "catorcenal":
      return `${r.frecuencia === "semanal" ? "Cada semana" : "Cada 14 días"} desde ${r.desde ? shortDate(r.desde) : "—"}`;
    default:
      return `${FREQ.find(([f]) => f === r.frecuencia)?.[1]} · día ${r.dia ?? 1}`;
  }
}

type Draft = {
  nombre: string;
  tipo: "gasto" | "ingreso";
  monto: string;
  frecuencia: Frequency;
  dia: string;
  dia2: string;
  desde: string;
  fecha_unica: string;
  num_pagos: string;
  categoria: string;
  medio: number | null;
  activo: boolean;
};

function RecurringModal({ rec, cards, cats, onClose }: { rec?: Recurring; cards: Card[]; cats: Category[]; onClose: () => void }) {
  const save = useSaveRecurring();
  const del = useDeleteRecurring();
  const [d, setD] = useState<Draft>({
    nombre: rec?.nombre ?? "",
    tipo: rec?.tipo ?? "gasto",
    monto: rec?.monto ?? "",
    frecuencia: rec?.frecuencia ?? "mensual",
    dia: rec?.dia?.toString() ?? "",
    dia2: rec?.dia2?.toString() ?? "",
    desde: rec?.desde ?? todayIso(),
    fecha_unica: rec?.fecha_unica ?? "",
    num_pagos: rec?.num_pagos?.toString() ?? "",
    categoria: rec?.categoria?.toString() ?? "",
    medio: rec?.medio ?? null,
    activo: rec?.activo ?? true,
  });
  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setD({ ...d, [k]: v });
  const f = d.frecuencia;
  const byDay = ["mensual", "bimestral", "anual", "quincenal"].includes(f);
  const int = (v: string) => (v === "" ? null : Number(v));

  const submit = () =>
    save.mutate(
      {
        ...(rec ? { id: rec.id } : {}),
        nombre: d.nombre.trim(),
        tipo: d.tipo,
        monto: d.monto,
        frecuencia: f,
        dia: byDay ? int(d.dia) : null,
        dia2: f === "quincenal" ? int(d.dia2) : null,
        desde: f === "unica" ? null : d.desde || null,
        fecha_unica: f === "unica" ? d.fecha_unica || null : null,
        num_pagos: f === "unica" ? null : int(d.num_pagos),
        categoria: int(d.categoria),
        medio: d.medio,
        activo: d.activo,
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={rec ? `Editar ${rec.nombre}` : "Nuevo fijo o programado"}
      onClose={onClose}
      onSubmit={submit}
      busy={save.isPending}
      error={save.error?.message ?? del.error?.message}
      footer={
        rec && (
          <button
            type="button"
            className="ghost danger"
            disabled={del.isPending}
            onClick={() => {
              if (confirm(`¿Borrar "${rec.nombre}"? Los pagos ya registrados se conservan en Movimientos.`))
                del.mutate(rec.id, { onSuccess: onClose });
            }}
          >
            Borrar
          </button>
        )
      }
    >
      <div className="form-grid">
        <Field label="Nombre">
          <input value={d.nombre} onChange={(e) => set("nombre", e.target.value)} required maxLength={80} />
        </Field>
        <Field label="Tipo">
          <select value={d.tipo} onChange={(e) => set("tipo", e.target.value as Draft["tipo"])}>
            <option value="gasto">Gasto</option>
            <option value="ingreso">Ingreso</option>
          </select>
        </Field>
        <Field label="Monto">
          <MoneyInput value={d.monto} onChange={(v) => set("monto", v)} required />
        </Field>
        <Field label="¿Cada cuándo?">
          <select value={f} onChange={(e) => set("frecuencia", e.target.value as Frequency)}>
            {FREQ.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </Field>
        {f === "unica" && (
          <Field label="Fecha">
            <input type="date" value={d.fecha_unica} onChange={(e) => set("fecha_unica", e.target.value)} required />
          </Field>
        )}
        {byDay && (
          <Field label={f === "quincenal" ? "Primer día" : "Día del mes"}>
            <input type="number" min="1" max="31" value={d.dia} onChange={(e) => set("dia", e.target.value)} required />
          </Field>
        )}
        {f === "quincenal" && (
          <Field label="Segundo día">
            <input type="number" min="1" max="31" value={d.dia2} onChange={(e) => set("dia2", e.target.value)} required />
          </Field>
        )}
        {f !== "unica" && (
          <>
            <Field label={f === "semanal" || f === "catorcenal" ? "Primera fecha" : "Desde"}>
              <input type="date" value={d.desde} onChange={(e) => set("desde", e.target.value)} required />
            </Field>
            <Field label="Número de pagos" hint="Vacío = sin fin">
              <input type="number" min="1" value={d.num_pagos} onChange={(e) => set("num_pagos", e.target.value)} />
            </Field>
          </>
        )}
        <Field label="Categoría">
          <select value={d.categoria} onChange={(e) => set("categoria", e.target.value)}>
            <option value="">Sin categoría</option>
            {cats
              .filter((c) => c.tipo === d.tipo)
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nombre}
                </option>
              ))}
          </select>
        </Field>
        <Field label={d.tipo === "ingreso" ? "Llega a" : "Se paga con"} hint="Con tarjeta de crédito se vuelve deuda, no sale de la quincena">
          <MedioSelect cards={cards} value={d.medio} onChange={(v) => set("medio", v)} credit={d.tipo === "gasto"} />
        </Field>
        {rec && (
          <label className="check wide">
            <input type="checkbox" checked={d.activo} onChange={(e) => set("activo", e.target.checked)} />
            Activo (desmárcalo para dejar de verlo en la agenda sin borrar su historial)
          </label>
        )}
      </div>
    </Modal>
  );
}

export function FijosPage() {
  const recs = useRecurring();
  const cards = useCards();
  const cats = useCategories();
  const [edit, setEdit] = useState<Recurring | "new" | null>(null);
  const cardName = (id: number | null) => (id ? (cards.data?.find((c) => c.id === id)?.nombre ?? "—") : "Efectivo");

  return (
    <>
      <div className="bar">
        <h1>Fijos y programados</h1>
        <button className="pri" onClick={() => setEdit("new")}>
          Agregar
        </button>
      </div>
      <p className="note">Lo que se repite (renta, colegiatura, nómina) o un pago único a futuro. Cada fecha aparece en la Agenda.</p>
      <section className="panel">
        {recs.isPending ? (
          <State kind="loading">Cargando…</State>
        ) : recs.isError ? (
          <State kind="error">{recs.error.message}</State>
        ) : recs.data.length === 0 ? (
          <State kind="empty">Sin fijos. Agrega tu nómina y tus pagos recurrentes.</State>
        ) : (
          <div className="scroll">
            <table className="dense">
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Cuándo</th>
                  <th className="hide-sm">Medio</th>
                  <th className="r">Monto</th>
                  <th>
                    <span className="sr-only">Acciones</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {recs.data.map((r) => (
                  <tr key={r.id} className={r.activo ? "" : "done"}>
                    <td>
                      <span className="nm">{r.nombre}</span>
                      {!r.activo && <span className="pill">inactivo</span>}
                      {r.num_pagos ? <span className="pill">{r.num_pagos} pagos</span> : null}
                    </td>
                    <td>{when(r)}</td>
                    <td className="hide-sm">{cardName(r.medio)}</td>
                    <td className={`r num ${r.tipo === "ingreso" ? "ok" : ""}`}>
                      {r.tipo === "ingreso" ? "+" : "−"}
                      {money(r.monto)}
                    </td>
                    <td className="r">
                      <button className="ghost sm" onClick={() => setEdit(r)}>
                        Editar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {edit && (
        <RecurringModal
          rec={edit === "new" ? undefined : edit}
          cards={cards.data ?? []}
          cats={cats.data ?? []}
          onClose={() => setEdit(null)}
        />
      )}
    </>
  );
}
