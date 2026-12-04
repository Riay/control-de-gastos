import { useState } from "react";

import { useCards } from "../../api/hooks";
import type { Card } from "../../api/types";
import { State } from "../../components/State";
import { money, money0, shortDate, todayIso, toNumber } from "../../lib/format";
import { CardFormModal, StatementModal, SyncModal } from "./CardForms";

type Dialog = { kind: "edit" | "edo" | "sync"; card?: Card } | null;

function cycleText(c: Card): string {
  if (c.ciclo === "semanal") return `Corte semanal · ${c.dias_pago ?? 0} días para pagar`;
  return [c.dia_corte && `corta el ${c.dia_corte}`, c.dia_pago && `paga el ${c.dia_pago}`].filter(Boolean).join(" · ");
}

function CreditCard({ c, open }: { c: Card; open: (d: Dialog) => void }) {
  const e = c.estado;
  if (!e) return null;
  const uso = toNumber(e.uso);
  return (
    <article className="card-item">
      <header>
        <h3>{c.nombre}</h3>
        <span className="mut">
          Tasa {toNumber(c.tasa_anual)}% · {cycleText(c)}
          {!c.activo && " · inactiva"}
        </span>
        <div className="acts grow-left">
          <button className="sm" onClick={() => open({ kind: "edo", card: c })}>
            Capturar estado de cuenta
          </button>
          <button className="sm" onClick={() => open({ kind: "sync", card: c })}>
            Actualizar con mi banco
          </button>
          <button className="ghost sm" onClick={() => open({ kind: "edit", card: c })}>
            Editar
          </button>
        </div>
      </header>
      <dl className="kv">
        <div>
          <dt>Deuda actual</dt>
          <dd className="num">{money(e.saldo)}</dd>
        </div>
        <div>
          <dt>Disponible</dt>
          <dd className="num">{money(e.disponible)}</dd>
        </div>
        <div>
          <dt>{e.estado_vigente ? "Te falta para no pagar intereses" : "Para no pagar intereses"}</dt>
          <dd className="num">{money(e.para_no_intereses)}</dd>
          {e.fecha_limite && (
            <small>{e.fecha_limite < todayIso() ? `el límite fue el ${shortDate(e.fecha_limite)}` : `antes del ${shortDate(e.fecha_limite)}`}</small>
          )}
        </div>
        <div>
          <dt>{e.estado_vigente ? "Te falta del mínimo" : "Mínimo aprox."}</dt>
          {e.estado_vigente && toNumber(e.minimo) <= 0 ? (
            <dd className="num ok">Cubierto</dd>
          ) : (
            <dd className={`num ${toNumber(e.minimo) > 0 ? "red" : "ok"}`}>{money(e.minimo)}</dd>
          )}
          {e.vencido && <small className="red">Vencido: el banco cobra cargo por atraso</small>}
        </div>
        <div>
          <dt>Intereses si solo pagas el mínimo</dt>
          <dd className={`num ${toNumber(e.interes_mensual) > 0 ? "red" : ""}`}>≈ {money0(e.interes_mensual)}/mes</dd>
        </div>
        <div>
          <dt>Mensualidades MSI</dt>
          <dd className="num">{money(e.msi_mensual)}</dd>
        </div>
      </dl>
      {e.estado_vigente && e.corte && e.fecha_limite ? (
        <p className="mut small edo-line">
          Estado de cuenta del {shortDate(e.corte)} · límite {shortDate(e.fecha_limite)} · mínimo {money(e.minimo_estado)} · abonado{" "}
          {money(e.abonado_estado)}
        </p>
      ) : (
        <p className="mut small edo-line">Sin estado de cuenta vigente: los montos son estimados. Captura el más reciente.</p>
      )}
      <div className="meter" role="meter" aria-valuenow={Math.round(uso * 100)} aria-valuemin={0} aria-valuemax={100} aria-label="Uso del límite">
        <i className={uso > 0.7 ? "hi" : ""} style={{ width: `${Math.min(100, uso * 100)}%` }} />
      </div>
      <p className="mut small">
        {uso > 1 ? (
          <b className="red">Sobregirada por {money(toNumber(e.saldo) - toNumber(c.limite))}. </b>
        ) : null}
        Uso del límite: {Math.round(uso * 100)}% de {money0(c.limite)}
        {uso > 0.3 && uso <= 1 ? " · arriba de 30% afecta tu historial crediticio" : ""}
      </p>
    </article>
  );
}

export function TarjetasPage() {
  const cards = useCards();
  const [dialog, setDialog] = useState<Dialog>(null);
  const close = () => setDialog(null);
  if (cards.isPending) return <State kind="loading">Cargando tarjetas…</State>;
  if (cards.isError) return <State kind="error">{cards.error.message}</State>;
  const credit = cards.data.filter((c) => c.tipo === "credito");
  const debit = cards.data.filter((c) => c.tipo === "debito");
  const ranking = [...credit].sort((a, b) => toNumber(b.estado?.costo_mensual) - toNumber(a.estado?.costo_mensual));

  return (
    <>
      <div className="bar">
        <h1>Tarjetas y cuentas</h1>
        <button className="pri" onClick={() => setDialog({ kind: "edit" })}>
          Agregar tarjeta o cuenta
        </button>
      </div>
      {credit.length === 0 ? (
        <State kind="empty">Aún no tienes tarjetas de crédito. Agrégalas con el botón de arriba o importa tu respaldo.</State>
      ) : (
        <div className="cards">
          {ranking.map((c) => (
            <CreditCard key={c.id} c={c} open={setDialog} />
          ))}
        </div>
      )}
      {debit.length > 0 && (
        <section className="panel">
          <h2>Cuentas de débito</h2>
          <ul className="plain">
            {debit.map((c) => (
              <li key={c.id}>
                {c.nombre}
                {c.ultimos4 && <span className="mut"> · {c.ultimos4}</span>}{" "}
                <button className="ghost sm" onClick={() => setDialog({ kind: "edit", card: c })}>
                  Editar
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {dialog?.kind === "edit" && <CardFormModal card={dialog.card} onClose={close} />}
      {dialog?.kind === "edo" && dialog.card && <StatementModal card={dialog.card} onClose={close} />}
      {dialog?.kind === "sync" && dialog.card && <SyncModal card={dialog.card} onClose={close} />}
    </>
  );
}
