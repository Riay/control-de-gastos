import { type ReactNode, useState } from "react";
import { Link } from "react-router-dom";

import { useAgenda, useCards, useDebts, useMovements, useSession, useSummary } from "../../api/hooks";
import { IconArrow, IconCard, IconClock, IconDebt, IconRepeat, IconWallet } from "../../components/Icons";
import { MonthPicker } from "../../components/MonthPicker";
import { SpendChart } from "../../components/SpendChart";
import { State } from "../../components/State";
import {
  agendaItems,
  gastoAcumulado,
  pendientes,
  quincenaDe,
  relativo,
  saludo,
  urgentes,
} from "../../lib/dashboard";
import { currentMonth, money, money0, shiftMonth, shortDate, todayIso, toNumber } from "../../lib/format";

const LARGA = new Intl.DateTimeFormat("es-MX", { weekday: "long", day: "numeric", month: "long" });

export function ResumenPage() {
  const hoy = todayIso();
  const esteMes = currentMonth();
  const [mes, setMes] = useState(esteMes);
  const session = useSession();
  const summary = useSummary(mes);
  const actualSummary = useSummary(esteMes);
  const cards = useCards();
  const debts = useDebts();
  const agenda = useAgenda(esteMes);
  const movs = useMovements(esteMes);
  const movsPrev = useMovements(shiftMonth(esteMes, -1));

  const items = agenda.data ? agendaItems(agenda.data, hoy) : [];
  const faltan = pendientes(items);
  const q = quincenaDe(hoy);
  const porPagarQ = faltan.filter((i) => i.quincena <= q).reduce((a, i) => a + i.falta, 0);
  const proximo = faltan[0];
  const nUrg = urgentes(items, hoy);

  const pagos = (cards.data ?? [])
    .filter((c) => c.tipo === "credito" && c.estado && toNumber(c.estado.saldo) > 0)
    .map((c) => ({ c, e: c.estado! }))
    .sort((a, b) => (a.e.fecha_limite ?? "9999").localeCompare(b.e.fecha_limite ?? "9999"));
  const deudaTarjetas = pagos.reduce((a, x) => a + toNumber(x.e.saldo), 0);
  const debo = (debts.data ?? []).filter((d) => d.tipo === "debo" && toNumber(d.falta) > 0);
  const deudaSinFecha = debo.reduce((a, d) => a + toNumber(d.falta), 0);

  const dia = Number(hoy.slice(8, 10));
  const serie = movs.data ? gastoAcumulado(movs.data.results, esteMes, dia) : [];
  const seriePrev = movsPrev.data ? gastoAcumulado(movsPrev.data.results, shiftMonth(esteMes, -1)) : [];
  const diasMes = new Date(Number(esteMes.slice(0, 4)), Number(esteMes.slice(5, 7)), 0).getDate();
  const gastoHoy = serie.at(-1) ?? 0;
  const gastoPrevMismoDia = seriePrev[Math.min(dia, seriePrev.length) - 1] ?? 0;
  const delta = gastoPrevMismoDia > 0 ? Math.round(((gastoHoy - gastoPrevMismoDia) / gastoPrevMismoDia) * 100) : null;

  const nombre = session.data?.demo ? "" : (session.data?.username ?? "");
  const disponible = toNumber(actualSummary.data?.disponible);

  return (
    <>
      <header className="greet">
        <h1>
          {saludo(new Date().getHours())}
          {nombre && `, ${nombre.charAt(0).toUpperCase()}${nombre.slice(1)}`}
        </h1>
        <p className="mut">
          <span className="cap">{LARGA.format(new Date())}</span>
          {agenda.data && (
            <>
              {" · "}
              {nUrg === 0 ? (
                "nada por pagar en los próximos 2 días"
              ) : (
                <b className="ink">
                  {nUrg} {nUrg === 1 ? "pago" : "pagos"} en los próximos 2 días
                </b>
              )}
            </>
          )}
        </p>
      </header>

      <div className="dash">
        <div className="dash-main">
          <div className="stats">
            <Stat
              icon={<IconWallet />}
              label="Disponible este mes"
              value={actualSummary.data ? money0(disponible) : "—"}
              tone={disponible < 0 ? "red" : undefined}
              sub="ingresos menos gastos y pagos"
            />
            <Stat
              icon={<IconClock />}
              label="Por pagar esta quincena"
              value={agenda.data ? money0(porPagarQ) : "—"}
              sub={`${faltan.filter((i) => i.quincena <= q).length} pagos pendientes`}
            />
            <Stat
              icon={<IconCard />}
              label="Deuda en tarjetas"
              value={cards.data ? money0(deudaTarjetas) : "—"}
              sub={`${pagos.length} tarjetas con saldo`}
            />
            <Stat
              icon={<IconDebt />}
              label="Deudas sin fecha"
              value={debts.data ? money0(deudaSinFecha) : "—"}
              sub={`${debo.length} por pagar`}
            />
          </div>

          <section className="tile chart-tile">
            <div className="tile-head">
              <div>
                <h2>Gasto del mes</h2>
                <p className="mut small">
                  Llevas <b className="ink num">{money0(gastoHoy)}</b>
                  {delta !== null && (
                    <>
                      {" · "}
                      <span className={delta > 0 ? "red" : "ok"}>
                        {delta > 0 ? "+" : ""}
                        {delta}% contra el mes pasado al día {dia}
                      </span>
                    </>
                  )}
                </p>
              </div>
              <ul className="legend small mut">
                <li>
                  <i className="sw now" /> Este mes
                </li>
                <li>
                  <i className="sw prev" /> Mes pasado
                </li>
              </ul>
            </div>
            {movs.isPending ? (
              <State kind="loading">Cargando movimientos…</State>
            ) : movs.isError ? (
              <State kind="error">{movs.error.message}</State>
            ) : (
              <SpendChart
                actual={serie}
                anterior={seriePrev}
                dias={diasMes}
                label={`Gasto acumulado: ${money0(gastoHoy)} al día ${dia}, contra ${money0(gastoPrevMismoDia)} el mes pasado.`}
              />
            )}
          </section>

      <section className="tile">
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
                      <td className="r num">{money0(deudaTarjetas)}</td>
                    </tr>
                </tfoot>
              </table>
            </div>
          )}
      </section>
        </div>

        <aside className="dash-side">
          <section className="feature">
            <p className="eyebrow">Próximo pago</p>
            {agenda.isPending ? (
              <p>Cargando…</p>
            ) : !proximo ? (
              <>
                <h2>Todo pagado este mes</h2>
                <p className="feature-mut">No quedan pagos pendientes en la agenda.</p>
              </>
            ) : (
              <>
                <h2>{proximo.nombre}</h2>
                <p className="big num">{money(proximo.falta)}</p>
                <p className={proximo.vencido ? "due late" : "feature-mut"}>
                  {proximo.vencido ? "Vencido · " : ""}
                  {shortDate(proximo.fecha)} · {relativo(proximo.fecha, hoy)}
                </p>
                <div className="meter on-dark" aria-hidden="true">
                  <i style={{ width: `${proximo.monto > 0 ? Math.min(100, (proximo.pagado / proximo.monto) * 100) : 0}%` }} />
                </div>
                <p className="feature-mut small">
                  {proximo.pagado > 0 ? `Llevas ${money0(proximo.pagado)} de ${money0(proximo.monto)}` : "Sin abonos todavía"}
                </p>
              </>
            )}
            <Link className="feature-btn" to="/agenda">
              Ir a la agenda <IconArrow />
            </Link>
          </section>

          <section className="tile">
            <div className="tile-head">
              <h2>Tus pendientes</h2>
              <span className="mut small">{faltan.length} este mes</span>
            </div>
            {agenda.isError ? (
              <State kind="error">{agenda.error.message}</State>
            ) : faltan.length === 0 && agenda.data ? (
              <State kind="empty">Sin pendientes.</State>
            ) : (
              <ul className="todo">
                {faltan.slice(0, 6).map((i) => (
                  <li key={i.key}>
                    <span className="chip" aria-hidden="true">
                      {i.tipo === "tarjeta" ? <IconCard /> : <IconRepeat />}
                    </span>
                    <span className="todo-txt">
                      <span className="nm">{i.nombre}</span>
                      <span className={`small ${i.vencido ? "red" : "mut"}`}>
                        {i.vencido ? "Vencido · " : ""}
                        {shortDate(i.fecha)} · {relativo(i.fecha, hoy)}
                      </span>
                    </span>
                    <span className="num r">{money0(i.falta)}</span>
                  </li>
                ))}
              </ul>
            )}
            {faltan.length > 6 && (
              <Link className="more" to="/agenda">
                Ver {faltan.length - 6} más en la agenda
              </Link>
            )}
          </section>
        </aside>
      </div>

      <section className="panel">
        <div className="bar">
          <h2>Detalle del mes</h2>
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
      </section>

    </>
  );
}

function Stat({
  icon,
  label,
  value,
  sub,
  tone,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  sub: string;
  tone?: "red";
}) {
  return (
    <div className="stat">
      <span className="chip" aria-hidden="true">
        {icon}
      </span>
      <p className={`stat-v num ${tone ?? ""}`}>{value}</p>
      <p className="stat-l">{label}</p>
      <p className="mut small">{sub}</p>
    </div>
  );
}
