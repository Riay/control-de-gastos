import { useState } from "react";

import { useCards, useSummary } from "../../api/hooks";
import { MonthPicker } from "../../components/MonthPicker";
import { State } from "../../components/State";
import { currentMonth, money, money0, shortDate, toNumber } from "../../lib/format";

export function ResumenPage() {
  const [mes, setMes] = useState(currentMonth());
  const summary = useSummary(mes);
  const cards = useCards();

  const pagos = (cards.data ?? [])
    .filter((c) => c.tipo === "credito" && c.estado && toNumber(c.estado.saldo) > 0)
    .map((c) => ({ c, e: c.estado! }))
    .sort((a, b) => (a.e.fecha_limite ?? "9999").localeCompare(b.e.fecha_limite ?? "9999"));
  const deudaTotal = pagos.reduce((a, x) => a + toNumber(x.e.saldo), 0);

  return (
    <>
      <div className="bar">
        <h1>Resumen</h1>
        <MonthPicker mes={mes} onChange={setMes} />
      </div>

      {summary.isPending ? (
        <State kind="loading">Calculando…</State>
      ) : summary.isError ? (
        <State kind="error">{summary.error.message}</State>
      ) : (
        <>
          <p className={`headline ${toNumber(summary.data.disponible) < 0 ? "red" : ""}`}>
            Tienes <b className="num">{money(summary.data.disponible)}</b> disponibles
          </p>
          <dl className="kpis">
            <div>
              <dt>Ingresos</dt>
              <dd className="num ok">{money(summary.data.ingresos)}</dd>
            </div>
            <div>
              <dt>Gastos en efectivo y débito</dt>
              <dd className="num">{money(summary.data.gastos_efectivo)}</dd>
            </div>
            <div>
              <dt>Gastos con tarjeta de crédito</dt>
              <dd className="num">{money(summary.data.gastos_credito)}</dd>
            </div>
            <div>
              <dt>Pagos a tarjetas</dt>
              <dd className="num">{money(summary.data.pagos_tarjetas)}</dd>
            </div>
            <div>
              <dt>Ahorro</dt>
              <dd className="num">{money(summary.data.ahorro)}</dd>
            </div>
          </dl>
          <p className="note">Lo que gastas con tarjeta de crédito no sale de tu bolsa este mes: se vuelve deuda.</p>
        </>
      )}

      <section className="panel">
        <h2>Pagos de tarjetas</h2>
        {cards.isPending ? (
          <State kind="loading">Cargando tarjetas…</State>
        ) : cards.isError ? (
          <State kind="error">{cards.error.message}</State>
        ) : pagos.length === 0 ? (
          <State kind="empty">Sin deuda en tarjetas de crédito.</State>
        ) : (
          <div className="scroll">
            <table className="dense">
              <thead>
                <tr>
                  <th>Tarjeta</th>
                  <th>Límite de pago</th>
                  <th className="r">Mínimo</th>
                  <th className="r">Para no generar intereses</th>
                  <th className="r">Deuda</th>
                </tr>
              </thead>
              <tbody>
                {pagos.map(({ c, e }) => (
                  <tr key={c.id}>
                    <td>{c.nombre}</td>
                    <td className="num">
                      {e.fecha_limite ? shortDate(e.fecha_limite) : <span className="mut">sin estado</span>}
                      {e.vencido && <b className="red small"> vencido</b>}
                    </td>
                    <td className={`r num ${toNumber(e.minimo) > 0 ? "red" : "ok"}`}>
                      {toNumber(e.minimo) > 0 ? money(e.minimo) : "Cubierto"}
                      {!e.estado_vigente && toNumber(e.minimo) > 0 && <small className="sub mut">estimado</small>}
                    </td>
                    <td className="r num">{money(e.para_no_intereses)}</td>
                    <td className="r num">{money(e.saldo)}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <td colSpan={4}>Deuda total en tarjetas</td>
                  <td className="r num">{money0(deudaTotal)}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
