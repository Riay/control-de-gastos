import { useEffect, useRef, useState } from "react";

import { useCards, useCreateMovement, useDebts, useDeleteDebt, usePayoffPlan, useSaveDebt } from "../../api/hooks";
import type { Card, Debt, PayoffResult, Strategy } from "../../api/types";
import { Field, MedioSelect, MoneyInput } from "../../components/fields";
import { Modal } from "../../components/Modal";
import { State } from "../../components/State";
import { money, money0, todayIso, toNumber } from "../../lib/format";

const STRATEGIES: [Strategy, string, string][] = [
  ["avalancha", "Avalancha", "primero la tasa más alta (pagas menos intereses)"],
  ["bola_de_nieve", "Bola de nieve", "primero el saldo más chico (liquidas antes una)"],
];

const MONTH_SHORT = new Intl.DateTimeFormat("es-MX", { month: "short", year: "2-digit" });
const MONTH_LONG = new Intl.DateTimeFormat("es-MX", { month: "long", year: "numeric" });
const monthFromNow = (n: number, long = false) => {
  const d = new Date();
  const m = new Date(d.getFullYear(), d.getMonth() + n, 1);
  return (long ? MONTH_LONG : MONTH_SHORT).format(m).replace(".", "");
};

// Preferencias de esta vista: solo comodidad del navegador, nunca datos de dinero.
function remembered(key: string, fallback: string): string {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}
function remember(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* modo privado o almacenamiento bloqueado: se ignora */
  }
}

/** Ancho real del contenedor, para dibujar el SVG a escala 1:1 (texto legible en celular y PC). */
function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => setWidth(Math.round(entry!.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

/** Deuda total mes a mes. SVG propio: una sola serie no justifica una librería de gráficas. */
function DebtChart({ serie }: { serie: string[] }) {
  const [ref, W] = useWidth<HTMLDivElement>();
  const values = serie.map(toNumber);
  const n = values.length - 1;
  const max = Math.max(...values) || 1;
  const narrow = W < 520;
  const H = narrow ? 180 : 220;
  const L = narrow ? 58 : 72;
  const R = 12;
  const T = 12;
  const B = 28;
  const x = (i: number) => L + ((W - L - R) * i) / Math.max(n, 1);
  const y = (v: number) => T + (H - T - B) * (1 - v / max);
  const pts = values.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const step = Math.max(1, Math.ceil(n / (narrow ? 3 : 6)));
  const ticks: number[] = [];
  for (let i = 0; i <= n; i += step) ticks.push(i);
  if (ticks[ticks.length - 1] !== n && n - ticks[ticks.length - 1]! > step / 2) ticks.push(n);
  return (
    <div ref={ref} className="chart-box">
      {W > 0 && n >= 1 && (
        <svg className="chart" width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Deuda total por mes: de ${money0(max)} a ${money0(values[n])} en ${n} meses`}>
          {[0, 0.5, 1].map((f) => (
            <g key={f}>
              <line x1={L} x2={W - R} y1={y(max * f)} y2={y(max * f)} className="grid" />
              <text x={L - 8} y={y(max * f) + 4} textAnchor="end">
                {money0(max * f)}
              </text>
            </g>
          ))}
          <polygon points={`${x(0)},${y(0)} ${pts} ${x(n)},${y(0)}`} className="area" />
          <polyline points={pts} className="line" />
          {ticks.map((i) => (
            <text key={i} x={x(i)} y={H - 8} textAnchor={i === 0 ? "start" : i === n ? "end" : "middle"}>
              {monthFromNow(i)}
            </text>
          ))}
        </svg>
      )}
    </div>
  );
}

function Headline({ r, total }: { r: PayoffResult; total: number }) {
  if (!r.termina)
    return (
      <p className="headline red">
        Con <b className="num">{money0(r.presupuesto)}</b> al mes la deuda no se termina de pagar
      </p>
    );
  return (
    <p className="headline">
      Sin deudas en <b>{monthFromNow(r.meses, true)}</b>: {r.meses} {r.meses === 1 ? "mes" : "meses"}
      <small className="sub">
        Pagando {money0(r.presupuesto)} al mes liquidas {money0(total)} y pagas {money(r.intereses)} de intereses con IVA.
      </small>
    </p>
  );
}

function DebtModal({ debt, onClose }: { debt?: Debt; onClose: () => void }) {
  const save = useSaveDebt();
  const del = useDeleteDebt();
  const [f, setF] = useState({
    nombre: debt?.nombre ?? "",
    tipo: debt?.tipo ?? ("debo" as Debt["tipo"]),
    monto: debt?.monto ?? "",
    nota: debt?.nota ?? "",
  });
  return (
    <Modal
      title={debt ? `Editar ${debt.nombre}` : "Nueva deuda o préstamo"}
      onClose={onClose}
      onSubmit={() => save.mutate({ ...(debt ? { id: debt.id } : {}), ...f, nombre: f.nombre.trim(), nota: f.nota.trim() }, { onSuccess: onClose })}
      busy={save.isPending}
      error={save.error?.message ?? del.error?.message}
      footer={
        debt && (
          <button
            type="button"
            className="ghost danger"
            onClick={() => confirm(`¿Borrar "${debt.nombre}"? Los abonos ya registrados se quedan en Movimientos.`) && del.mutate(debt.id, { onSuccess: onClose })}
          >
            Borrar
          </button>
        )
      }
    >
      <div className="form-grid">
        <Field label="¿Con quién o de qué?" wide>
          <input value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} placeholder="Ej. Préstamo de Cris, tanda, dentista" required maxLength={80} />
        </Field>
        <Field label="Tipo">
          <select value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value as Debt["tipo"] })}>
            <option value="debo">Yo debo</option>
            <option value="me_deben">Me deben</option>
          </select>
        </Field>
        <Field label="Monto total">
          <MoneyInput value={f.monto} onChange={(v) => setF({ ...f, monto: v })} required />
        </Field>
        <Field label="Nota" hint="Opcional" wide>
          <input value={f.nota} onChange={(e) => setF({ ...f, nota: e.target.value })} maxLength={200} />
        </Field>
      </div>
    </Modal>
  );
}

function PayDebtModal({ debt, cards, onClose }: { debt: Debt; cards: Card[]; onClose: () => void }) {
  const create = useCreateMovement();
  const me = debt.tipo === "me_deben";
  const [monto, setMonto] = useState(debt.falta);
  const [fecha, setFecha] = useState(todayIso());
  const [medio, setMedio] = useState<number | null>(null);
  const tooMuch = toNumber(monto) > toNumber(debt.falta) + 0.005;
  return (
    <Modal
      title={`${me ? "Me pagaron" : "Abonar"} · ${debt.nombre}`}
      onClose={onClose}
      onSubmit={() =>
        !tooMuch &&
        create.mutate(
          {
            fecha,
            tipo: me ? "ingreso" : "gasto",
            monto,
            categoria: null,
            medio,
            destino: null,
            meses: 1,
            nota: `${me ? "Cobro" : "Abono"} ${debt.nombre}`,
            programado: fecha > todayIso(),
            deuda: debt.id,
          },
          { onSuccess: onClose },
        )
      }
      submitLabel={fecha > todayIso() ? "Programar" : "Registrar"}
      busy={create.isPending}
      error={tooMuch ? `Falta ${money(debt.falta)}; el abono no puede ser mayor.` : create.error?.message}
    >
      <p className="note">
        Total {money(debt.monto)} · {me ? "recibido" : "abonado"} {money(debt.abonado)} · falta <b>{money(debt.falta)}</b>
      </p>
      <div className="form-grid">
        <Field label="Monto">
          <MoneyInput value={monto} onChange={setMonto} required />
        </Field>
        <Field label="Fecha" hint="Si es futura, queda programada en la Agenda">
          <input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} required />
        </Field>
        <Field label={me ? "Entra a" : "Pagado con"} wide>
          <MedioSelect cards={cards} value={medio} onChange={setMedio} credit={!me} />
        </Field>
      </div>
    </Modal>
  );
}

/** Diferencia real entre estrategias con los saldos de hoy, sin afirmar lo que no ocurre. */
function compare(av: PayoffResult, bn: PayoffResult): string {
  const ahorro = toNumber(bn.intereses) - toNumber(av.intereses);
  const first = (r: PayoffResult) => r.orden[0]?.mes ?? Infinity;
  const parts: string[] = [];
  if (ahorro > 1) parts.push(`Avalancha te ahorra ${money(ahorro)} en intereses.`);
  else parts.push("Las dos estrategias cuestan prácticamente lo mismo en intereses.");
  if (first(bn) < first(av))
    parts.push(`Bola de nieve liquida tu primera tarjeta (${bn.orden[0]!.nombre}) ${first(av) - first(bn)} ${first(av) - first(bn) === 1 ? "mes" : "meses"} antes.`);
  return parts.join(" ");
}

type Dialog = { kind: "edit"; debt?: Debt } | { kind: "pay"; debt: Debt } | null;

export function DeudasPage() {
  const [monto, setMonto] = useState(() => remembered("plan.monto", ""));
  const [draft, setDraft] = useState(monto);
  const [est, setEst] = useState<Strategy>(() => remembered("plan.estrategia", "avalancha") as Strategy);
  const plan = usePayoffPlan(monto, est);
  const debts = useDebts();
  const cards = useCards();
  const [dialog, setDialog] = useState<Dialog>(null);

  // El monto se aplica al dejar de escribir, no en cada tecla.
  useEffect(() => {
    const t = setTimeout(() => {
      setMonto(draft);
      remember("plan.monto", draft);
    }, 400);
    return () => clearTimeout(t);
  }, [draft]);

  const data = plan.data;
  const sel = data?.resultados[est];
  const otra = data?.resultados[est === "avalancha" ? "bola_de_nieve" : "avalancha"];
  const total = data ? data.deudas.reduce((a, d) => a + toNumber(d.saldo), 0) : 0;
  const pendientes = (debts.data ?? []).filter((d) => toNumber(d.falta) > 0);
  const debo = pendientes.filter((d) => d.tipo === "debo").reduce((a, d) => a + toNumber(d.falta), 0);
  const meDeben = pendientes.filter((d) => d.tipo === "me_deben").reduce((a, d) => a + toNumber(d.falta), 0);

  return (
    <>
      <div className="bar">
        <h1>Plan de deudas</h1>
      </div>

      <section className="panel">
        {plan.isPending ? (
          <State kind="loading">Simulando…</State>
        ) : plan.isError ? (
          <State kind="error">{plan.error.message}</State>
        ) : data && data.deudas.length === 0 ? (
          <State kind="empty">No tienes deuda en tarjetas de crédito. Cuando registres saldos, aquí verás cuándo y cómo liquidarlas.</State>
        ) : (
          data &&
          sel && (
            <>
              <div className="form-grid controls">
                <Field label="Cuánto puedes pagar a tarjetas cada mes" hint={`Mínimos de este mes: ${money(data.minimos)}`}>
                  <MoneyInput value={draft} onChange={setDraft} placeholder={data.sugerido} />
                </Field>
                <Field label="Estrategia">
                  <select
                    value={est}
                    onChange={(e) => {
                      setEst(e.target.value as Strategy);
                      remember("plan.estrategia", e.target.value);
                    }}
                  >
                    {STRATEGIES.map(([v, l, d]) => (
                      <option key={v} value={v}>
                        {l}: {d}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
              <Headline r={sel} total={total} />
              {!sel.termina && (
                <p className="warn">
                  Tus mínimos suman {money(data.minimos)}. Sube el monto mensual por encima de eso para que la deuda de {money0(total)} baje.
                </p>
              )}
              {sel.termina && sel.falta_para_minimos && (
                <p className="warn">Algunos meses el monto no alcanza para cubrir todos los mínimos: habría cargos por atraso.</p>
              )}
              <DebtChart serie={sel.serie} />
              <div className="two">
                <div>
                  <h2>Comparación</h2>
                  <div className="scroll">
                    <table className="dense">
                      <thead>
                        <tr>
                          <th>Estrategia</th>
                          <th className="r">Meses</th>
                          <th className="r">Intereses</th>
                          <th>Primera liquidada</th>
                        </tr>
                      </thead>
                      <tbody>
                        {STRATEGIES.map(([k, l]) => {
                          const r = data.resultados[k];
                          return (
                            <tr key={k} className={k === est ? "sel" : ""}>
                              <td>{l}</td>
                              <td className="r num">{r.termina ? r.meses : "No termina"}</td>
                              <td className="r num">{r.termina ? money(r.intereses) : "—"}</td>
                              <td>{r.orden[0] ? `${r.orden[0].nombre} (${monthFromNow(r.orden[0].mes)})` : "—"}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  {sel.termina && otra?.termina && <p className="note">{compare(data.resultados.avalancha, data.resultados.bola_de_nieve)}</p>}
                </div>
                <div>
                  <h2>Orden de liquidación</h2>
                  {sel.orden.length ? (
                    <ol className="order">
                      {sel.orden.map((o) => (
                        <li key={o.nombre}>
                          <b>{o.nombre}</b> <span className="mut">liquidada en {monthFromNow(o.mes, true)} (mes {o.mes})</span>
                        </li>
                      ))}
                    </ol>
                  ) : (
                    <p className="mut">Ninguna se liquida con este monto.</p>
                  )}
                </div>
              </div>
              <p className="note">
                Simulación con tus saldos actuales, sin compras nuevas, con la tasa e IVA de cada tarjeta. Cada mes cubre el mínimo de
                todas y el resto va a la tarjeta prioritaria. Es una herramienta de planeación, no asesoría financiera.
              </p>
            </>
          )
        )}
      </section>

      <section className="panel">
        <div className="qz-head">
          <h2>Deudas sin fecha</h2>
          <button className="sm" onClick={() => setDialog({ kind: "edit" })}>
            Agregar
          </button>
        </div>
        <p className="note">Préstamos de familiares, tandas o lo que te deben. Sin intereses: abónales cuando puedas o programa el pago.</p>
        {debts.isPending ? (
          <State kind="loading">Cargando…</State>
        ) : debts.isError ? (
          <State kind="error">{debts.error.message}</State>
        ) : debts.data.length === 0 ? (
          <State kind="empty">Sin deudas sin fecha.</State>
        ) : (
          <>
            <dl className="kpis compact">
              <div>
                <dt>Debes sin fecha</dt>
                <dd className={`num ${debo > 0 ? "red" : ""}`}>{money(debo)}</dd>
              </div>
              <div>
                <dt>Te deben</dt>
                <dd className="num ok">{money(meDeben)}</dd>
              </div>
            </dl>
            <div className="scroll">
              <table className="dense">
                <thead>
                  <tr>
                    <th>Concepto</th>
                    <th className="r hide-sm">Total</th>
                    <th className="r hide-sm">Abonado</th>
                    <th className="r">Falta</th>
                    <th>
                      <span className="sr-only">Acciones</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {debts.data.map((d) => {
                    const me = d.tipo === "me_deben";
                    const done = toNumber(d.falta) <= 0;
                    return (
                      <tr key={d.id} className={done ? "done" : ""}>
                        <td>
                          <span className="nm">{d.nombre}</span>
                          <span className="pill">{me ? "me deben" : "debo"}</span>
                          {d.nota && <small className="sub mut">{d.nota}</small>}
                        </td>
                        <td className="r num hide-sm">{money(d.monto)}</td>
                        <td className="r num hide-sm">{money(d.abonado)}</td>
                        <td className={`r num ${!done && !me ? "red" : ""}`}>{money(d.falta)}</td>
                        <td className="r">
                          <div className="acts">
                            {done ? (
                              <span className="ok small">Liquidada</span>
                            ) : (
                              <button className="pri sm" onClick={() => setDialog({ kind: "pay", debt: d })}>
                                {me ? "Me pagaron" : "Abonar"}
                              </button>
                            )}
                            <button className="ghost sm" onClick={() => setDialog({ kind: "edit", debt: d })}>
                              Editar
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      {dialog?.kind === "edit" && <DebtModal debt={dialog.debt} onClose={() => setDialog(null)} />}
      {dialog?.kind === "pay" && <PayDebtModal debt={dialog.debt} cards={cards.data ?? []} onClose={() => setDialog(null)} />}
    </>
  );
}
