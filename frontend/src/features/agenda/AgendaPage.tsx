import { useState } from "react";

import {
  useAdjustOccurrence,
  useAgenda,
  useCards,
  useDeleteMovementById,
  usePatchMovement,
  useUndefer,
} from "../../api/hooks";
import type { CardPayment, Fortnight, Occurrence, PlainMovement } from "../../api/types";
import { MonthPicker } from "../../components/MonthPicker";
import { State } from "../../components/State";
import { agendaItems, pendientes } from "../../lib/dashboard";
import { currentMonth, money, monthName, shortDate, todayIso, toNumber } from "../../lib/format";
import { AgendaBoard } from "./AgendaBoard";
import { CardPayModal, DeferCardModal } from "./CardModals";
import { AdjustModal, PayOccurrenceModal } from "./OccurrenceModals";

export type Dialog =
  | { kind: "pay"; occ: Occurrence }
  | { kind: "adjust"; occ: Occurrence }
  | { kind: "card-pay"; item: CardPayment }
  | { kind: "card-defer"; item: CardPayment }
  | null;

const day = (iso: string) => Number(iso.slice(8, 10));

type Row =
  | { kind: "p"; fecha: string; m: PlainMovement }
  | { kind: "o"; fecha: string; o: Occurrence }
  | { kind: "t"; fecha: string; x: CardPayment };

function OccurrenceRow({ o, open }: { o: Occurrence; open: (d: Dialog) => void }) {
  const ing = o.tipo === "ingreso";
  const undo = useDeleteMovementById();
  const restore = useAdjustOccurrence();
  return (
    <tr className={o.hecho ? "done" : ""}>
      <td className="num">{day(o.fecha)}</td>
      <td>
        <span className="nm">{o.nombre}</span>
        {o.total ? <span className="pill">{`${o.numero} de ${o.total}`}</span> : null}
        {o.aplazada && <span className="pill">aplazado del {shortDate(o.original)}</span>}
        {o.en_deuda && <span className="pill">pasado a Deudas</span>}
        {o.con_credito && !ing && <span className="pill">con crédito</span>}
        {o.parcial && (
          <small className="sub">
            {ing ? "Recibido" : "Abonado"} {money(o.pagado)} · falta <b className="red">{money(o.falta)}</b>
          </small>
        )}
      </td>
      <td className={`r num ${ing ? "ok" : ""}`}>
        {ing ? "+" : "−"}
        {money(o.monto)}
      </td>
      <td className="r">
        {restore.isError && <small className="red sub">{restore.error.message}</small>}
        <div className="acts">
          {o.en_deuda ? (
            <>
              <span className="mut small">En Deudas</span>
              <button
                className="ghost sm"
                disabled={restore.isPending}
                onClick={() => restore.mutate({ id: o.recurrente_id, ocurrencia: o.original, accion: "restaurar" })}
              >
                Regresar a la agenda
              </button>
            </>
          ) : o.hecho ? (
            <>
              <span className="ok small">{ing ? "Recibido" : "Pagado"}</span>
              <button
                className="ghost sm"
                disabled={undo.isPending}
                onClick={() => undo.mutate(o.movimientos[o.movimientos.length - 1]!)}
              >
                Deshacer
              </button>
            </>
          ) : (
            <>
              <button className="pri sm" onClick={() => open({ kind: "pay", occ: o })}>
                {ing ? "Ya llegó" : o.parcial ? "Abonar" : "Ya pagué"}
              </button>
              {o.aplazada ? (
                <button
                  className="ghost sm"
                  disabled={restore.isPending}
                  onClick={() => restore.mutate({ id: o.recurrente_id, ocurrencia: o.original, accion: "restaurar" })}
                >
                  Regresar fecha
                </button>
              ) : (
                <button className="ghost sm" onClick={() => open({ kind: "adjust", occ: o })}>
                  Más
                </button>
              )}
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

function ProgramRow({ m }: { m: PlainMovement }) {
  const patch = usePatchMovement();
  const ing = m.tipo === "ingreso";
  return (
    <tr>
      <td className="num">{day(m.fecha)}</td>
      <td>
        <span className="nm">{m.nota || (ing ? "Ingreso" : "Gasto")}</span>
        <span className="pill">programado</span>
      </td>
      <td className={`r num ${ing ? "ok" : ""}`}>
        {ing ? "+" : "−"}
        {money(m.monto)}
      </td>
      <td className="r">
        <button className="pri sm" disabled={patch.isPending} onClick={() => patch.mutate({ id: m.id, programado: false })}>
          {ing ? "Ya llegó" : "Ya pagué"}
        </button>
      </td>
    </tr>
  );
}

function CardRow({ x, open }: { x: CardPayment; open: (d: Dialog) => void }) {
  const undefer = useUndefer();
  return (
    <tr className={x.hecho ? "done" : ""}>
      <td className={`num ${x.vencido ? "red" : ""}`}>{day(x.fecha)}</td>
      <td>
        <span className="nm">Pago {x.nombre}</span>
        {!x.real && <span className="pill">estimado</span>}
        {x.semanal && <span className="pill">corte semanal</span>}
        {x.aplazado_de && <span className="pill">aplazado del {shortDate(x.aplazado_de)}</span>}
        {x.vencido && <b className="red small"> vencido</b>}
        {toNumber(x.costo_aplazar) > 0 && (
          <small className="sub red">Incluye {money(x.costo_aplazar)} de costo estimado por aplazar</small>
        )}
        {toNumber(x.pagado) > 0 && <small className="sub">Abonado {money(x.pagado)}</small>}
        {toNumber(x.opcional) > 0 && (
          <small className="sub mut">Para no generar intereses te faltan {money(x.opcional)} (opcional)</small>
        )}
        {x.futuro && <small className="sub mut">Sube su estado de cuenta cuando llegue para ver el monto real</small>}
      </td>
      <td className="r num">{x.hecho ? money(x.pagado) : `−${money(x.falta)}`}</td>
      <td className="r">
        <div className="acts">
          {x.hecho ? (
            <>
              <span className="ok small">Cubierto</span>
              {toNumber(x.opcional) > 0 && (
                <button className="ghost sm" onClick={() => open({ kind: "card-pay", item: x })}>
                  Abonar más
                </button>
              )}
            </>
          ) : (
            <>
              <button className="pri sm" onClick={() => open({ kind: "card-pay", item: x })}>
                Pagar
              </button>
              {x.aplazado_de ? (
                <button className="ghost sm" disabled={undefer.isPending} onClick={() => undefer.mutate(x.tarjeta_id)}>
                  Quitar aplazamiento
                </button>
              ) : (
                <button className="ghost sm" onClick={() => open({ kind: "card-defer", item: x })}>
                  Aplazar
                </button>
              )}
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

function FortnightSection({ q, second, open }: { q: Fortnight; second: boolean; open: (d: Dialog) => void }) {
  const credito = toNumber(q.fijos) - toNumber(q.fijos_efectivo);
  // Una sola lista ordenada por día: lo que vence primero, arriba.
  const rows: Row[] = [
    ...q.programados.map((m): Row => ({ kind: "p", fecha: m.fecha, m })),
    ...q.ocurrencias.map((o): Row => ({ kind: "o", fecha: o.fecha, o })),
    ...q.tarjetas.map((x): Row => ({ kind: "t", fecha: x.fecha, x })),
  ].sort((a, b) => a.fecha.localeCompare(b.fecha));
  const empty = rows.length === 0;
  return (
    <section className="panel qz">
      <header className="qz-head">
        <h2>
          {day(q.desde)}–{day(q.hasta)} de {monthName(q.desde)}
        </h2>
        <span className="mut small num">
          Pagado {money(q.pagado)} de {money(q.fijos)}
        </span>
      </header>
      <dl className="kpis compact">
        <div>
          <dt>Entra</dt>
          <dd className="num ok">{money(q.entra)}</dd>
        </div>
        <div>
          <dt>Fijos y programados</dt>
          <dd className="num">{money(q.fijos)}</dd>
        </div>
        <div>
          <dt>Tarjetas y otros pagos</dt>
          <dd className="num">{money(toNumber(q.tarjetas_pendiente) + toNumber(q.otros))}</dd>
        </div>
        <div>
          <dt>{second ? "Te queda al final del mes" : "Te queda"}</dt>
          <dd className={`num ${toNumber(q.queda) < 0 ? "red" : ""}`}>{money(q.queda)}</dd>
        </div>
      </dl>
      {credito > 0.5 && (
        <p className="note">{money(credito)} de los fijos se pagan con tarjeta de crédito: se vuelven deuda, no salen de esta quincena.</p>
      )}
      {second && (
        <p className="note">
          Incluye {money(Math.abs(toNumber(q.arrastre)))} que {toNumber(q.arrastre) < 0 ? "te faltan" : "te sobran"} de la primera quincena.
        </p>
      )}
      {empty ? (
        <State kind="empty">Nada en esta quincena.</State>
      ) : (
        <div className="scroll">
          <table className="dense ag">
            <thead>
              <tr>
                <th>Día</th>
                <th>Concepto</th>
                <th className="r">Monto</th>
                <th>
                  <span className="sr-only">Acciones</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) =>
                r.kind === "p" ? (
                  <ProgramRow key={`p${r.m.id}`} m={r.m} />
                ) : r.kind === "o" ? (
                  <OccurrenceRow key={`${r.o.recurrente_id}@${r.o.original}`} o={r.o} open={open} />
                ) : (
                  <CardRow key={`${r.x.tarjeta_id}@${r.x.clave}`} x={r.x} open={open} />
                ),
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

const VIEW_KEY = "agenda-vista";
const savedView = (): "lista" | "tablero" => {
  try {
    return localStorage.getItem(VIEW_KEY) === "tablero" ? "tablero" : "lista";
  } catch {
    return "lista";
  }
};

export function AgendaPage() {
  const [mes, setMes] = useState(currentMonth());
  const [view, setView] = useState(savedView);
  const [dialog, setDialog] = useState<Dialog>(null);
  const agenda = useAgenda(mes);
  const cards = useCards();
  const close = () => setDialog(null);
  const hoy = todayIso();

  const changeView = (v: "lista" | "tablero") => {
    setView(v);
    try {
      localStorage.setItem(VIEW_KEY, v);
    } catch {
      /* sin almacenamiento: dura solo esta visita */
    }
  };

  const items = agenda.data ? agendaItems(agenda.data, hoy) : [];
  const faltan = pendientes(items);
  const vencidos = faltan.filter((i) => i.vencido).length;
  const hechos = items.filter((i) => i.hecho).length;

  return (
    <>
      <div className="bar">
        <div>
          <h1>Agenda</h1>
          {agenda.data && (
            <p className="mut small counts">
              {faltan.length} pendientes
              {vencidos > 0 && (
                <>
                  {" · "}
                  <b className="red">
                    {vencidos} {vencidos === 1 ? "vencido" : "vencidos"}
                  </b>
                </>
              )}
              {" · "}
              {hechos} hechos
            </p>
          )}
        </div>
        <MonthPicker mes={mes} onChange={setMes} />
      </div>
      <div className="seg" role="tablist" aria-label="Vista de la agenda">
        {(["lista", "tablero"] as const).map((v) => (
          <button
            key={v}
            type="button"
            role="tab"
            aria-selected={view === v}
            className={view === v ? "on" : ""}
            onClick={() => changeView(v)}
          >
            {v === "lista" ? "Lista" : "Tablero"}
          </button>
        ))}
      </div>
      {agenda.isPending ? (
        <State kind="loading">Armando tu agenda…</State>
      ) : agenda.isError ? (
        <State kind="error">{agenda.error.message}</State>
      ) : view === "tablero" ? (
        <AgendaBoard agenda={agenda.data} hoy={hoy} open={setDialog} />
      ) : (
        agenda.data.quincenas.map((q, i) => <FortnightSection key={q.desde} q={q} second={i === 1} open={setDialog} />)
      )}
      {dialog?.kind === "pay" && <PayOccurrenceModal occ={dialog.occ} cards={cards.data ?? []} onClose={close} />}
      {dialog?.kind === "adjust" && <AdjustModal occ={dialog.occ} onClose={close} />}
      {dialog?.kind === "card-pay" && <CardPayModal item={dialog.item} cards={cards.data ?? []} onClose={close} />}
      {dialog?.kind === "card-defer" && (
        <DeferCardModal item={dialog.item} card={cards.data?.find((c) => c.id === dialog.item.tarjeta_id)} onClose={close} />
      )}
    </>
  );
}
