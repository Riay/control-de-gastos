import { type FormEvent, useState } from "react";

import { useCards, useCategories, useCreateMovement, useDeleteMovement, useMovements } from "../../api/hooks";
import type { MovementKind } from "../../api/types";
import { MonthPicker } from "../../components/MonthPicker";
import { State } from "../../components/State";
import { currentMonth, money, shortDate, todayIso } from "../../lib/format";

const KINDS: [MovementKind, string][] = [
  ["gasto", "Gasto"],
  ["ingreso", "Ingreso"],
  ["pago", "Pago a tarjeta"],
  ["ahorro", "Ahorro"],
];

function MovementForm() {
  const cards = useCards();
  const cats = useCategories();
  const create = useCreateMovement();
  const [f, setF] = useState({ fecha: todayIso(), tipo: "gasto" as MovementKind, monto: "", categoria: "", medio: "", destino: "", nota: "" });
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  const credit = (cards.data ?? []).filter((c) => c.tipo === "credito");
  const catList = (cats.data ?? []).filter((c) => c.tipo === (f.tipo === "ingreso" ? "ingreso" : "gasto"));

  const submit = (e: FormEvent) => {
    e.preventDefault();
    create.mutate(
      {
        fecha: f.fecha,
        tipo: f.tipo,
        monto: f.monto,
        categoria: f.categoria && (f.tipo === "gasto" || f.tipo === "ingreso") ? Number(f.categoria) : null,
        medio: f.medio ? Number(f.medio) : null,
        destino: f.tipo === "pago" && f.destino ? Number(f.destino) : null,
        meses: 1,
        nota: f.nota.trim(),
        programado: false,
      },
      { onSuccess: () => setF({ ...f, monto: "", nota: "" }) },
    );
  };

  return (
    <form className="panel form-grid" onSubmit={submit}>
      <h2>Nuevo movimiento</h2>
      <label>
        Tipo
        <select value={f.tipo} onChange={set("tipo")}>
          {KINDS.map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </label>
      <label>
        Fecha
        <input type="date" value={f.fecha} onChange={set("fecha")} required />
      </label>
      <label>
        Monto
        <input type="number" inputMode="decimal" min="0.01" step="0.01" value={f.monto} onChange={set("monto")} required />
      </label>
      {(f.tipo === "gasto" || f.tipo === "ingreso") && (
        <label>
          Categoría
          <select value={f.categoria} onChange={set("categoria")}>
            <option value="">Sin categoría</option>
            {catList.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nombre}
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        {f.tipo === "pago" ? "Pagas desde" : "Medio"}
        <select value={f.medio} onChange={set("medio")}>
          <option value="">Efectivo</option>
          {(cards.data ?? [])
            .filter((c) => f.tipo !== "pago" || c.tipo === "debito")
            .map((c) => (
              <option key={c.id} value={c.id}>
                {c.nombre}
              </option>
            ))}
        </select>
      </label>
      {f.tipo === "pago" && (
        <label>
          Tarjeta que pagas
          <select value={f.destino} onChange={set("destino")} required>
            <option value="">Elige…</option>
            {credit.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nombre}
              </option>
            ))}
          </select>
        </label>
      )}
      <label className="wide">
        Nota
        <input value={f.nota} onChange={set("nota")} maxLength={200} />
      </label>
      {create.isError && (
        <p className="err wide" role="alert">
          {create.error.message}
        </p>
      )}
      <div className="wide actions">
        <button className="pri" disabled={create.isPending}>
          {create.isPending ? "Guardando…" : "Guardar"}
        </button>
      </div>
    </form>
  );
}

export function MovimientosPage() {
  const [mes, setMes] = useState(currentMonth());
  const movs = useMovements(mes);
  const del = useDeleteMovement();

  return (
    <>
      <div className="bar">
        <h1>Movimientos</h1>
        <MonthPicker mes={mes} onChange={setMes} />
      </div>
      <MovementForm />
      <section className="panel">
        {movs.isPending ? (
          <State kind="loading">Cargando movimientos…</State>
        ) : movs.isError ? (
          <State kind="error">{movs.error.message}</State>
        ) : movs.data.results.length === 0 ? (
          <State kind="empty">Sin movimientos este mes.</State>
        ) : (
          <div className="scroll">
            <table className="dense">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Concepto</th>
                  <th className="hide-sm">Categoría</th>
                  <th className="hide-sm">Medio</th>
                  <th className="r">Monto</th>
                  <th>
                    <span className="sr-only">Acciones</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {movs.data.results.map((m) => (
                  <tr key={m.id} className={m.programado ? "mut" : ""}>
                    <td className="num">{shortDate(m.fecha)}</td>
                    <td>
                      {m.nota || KINDS.find(([k]) => k === m.tipo)?.[1]}
                      {m.programado && <span className="pill">programado</span>}
                      {m.meses > 1 && <span className="pill">{m.meses} MSI</span>}
                      <small className="show-sm mut">
                        {[m.categoria_nombre, m.medio_nombre].filter(Boolean).join(" · ")}
                      </small>
                    </td>
                    <td className="hide-sm">{m.categoria_nombre ?? "—"}</td>
                    <td className="hide-sm">{m.medio_nombre}</td>
                    <td className={`r num ${m.tipo === "ingreso" ? "ok" : ""}`}>
                      {m.tipo === "ingreso" ? "+" : "−"}
                      {money(m.monto)}
                    </td>
                    <td className="r">
                      <button
                        className="ghost sm"
                        aria-label={`Borrar ${money(m.monto)} del ${shortDate(m.fecha)}`}
                        disabled={del.isPending}
                        onClick={() => {
                          if (confirm(`¿Borrar ${money(m.monto)} del ${shortDate(m.fecha)}?`)) del.mutate(m);
                        }}
                      >
                        <span className="hide-sm">Borrar</span>
                        <span className="show-sm" aria-hidden="true">
                          ×
                        </span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
