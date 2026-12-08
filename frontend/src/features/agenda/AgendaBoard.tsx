import type { Agenda, CardPayment, Occurrence, PlainMovement } from "../../api/types";
import { IconCard, IconIncome, IconRepeat } from "../../components/Icons";
import { relativo } from "../../lib/dashboard";
import { addDays, money, monthName, shortDate, toNumber } from "../../lib/format";
import type { Dialog } from "./AgendaPage";

type Item =
  | { kind: "o"; key: string; fecha: string; hecho: boolean; o: Occurrence }
  | { kind: "t"; key: string; fecha: string; hecho: boolean; x: CardPayment }
  | { kind: "p"; key: string; fecha: string; hecho: boolean; m: PlainMovement };

const day = (iso: string) => Number(iso.slice(8, 10));

/** Vista de tablero: columnas Vencido · 1.ª quincena · 2.ª quincena · Hecho. */
export function AgendaBoard({ agenda, hoy, open }: { agenda: Agenda; hoy: string; open: (d: Dialog) => void }) {
  const cols: { id: string; title: string; tone?: "red" | "ok"; items: Item[] }[] = [
    { id: "venc", title: "Vencido", tone: "red", items: [] },
    ...agenda.quincenas.map((q) => ({
      id: q.desde,
      title: `${day(q.desde)}–${day(q.hasta)} de ${monthName(q.desde)}`,
      items: [] as Item[],
    })),
    { id: "hecho", title: "Hecho", tone: "ok", items: [] },
  ];

  agenda.quincenas.forEach((q, i) => {
    const items: Item[] = [
      ...q.ocurrencias
        .filter((o) => !o.en_deuda)
        .map((o): Item => ({ kind: "o", key: `o${o.recurrente_id}@${o.original}`, fecha: o.fecha, hecho: o.hecho, o })),
      ...q.tarjetas.map((x): Item => ({ kind: "t", key: `t${x.tarjeta_id}@${x.clave}`, fecha: x.fecha, hecho: x.hecho, x })),
      ...q.programados.map((m): Item => ({ kind: "p", key: `p${m.id}`, fecha: m.fecha, hecho: false, m })),
    ];
    for (const it of items) {
      const vencido = it.kind === "t" ? it.x.vencido || (!it.hecho && it.fecha < hoy) : !it.hecho && it.fecha < hoy;
      const col = it.hecho ? cols.at(-1)! : vencido ? cols[0]! : cols[i + 1]!;
      col.items.push(it);
    }
  });
  for (const c of cols) c.items.sort((a, b) => a.fecha.localeCompare(b.fecha));

  return (
    <div className="board" role="list" aria-label="Agenda en tablero">
      {cols.map((c) => (
        <section key={c.id} className={`board-col ${c.tone ?? ""}`} role="listitem" aria-label={c.title}>
          <header>
            <span className={`dot ${c.tone ?? ""}`} aria-hidden="true" />
            <h2>{c.title}</h2>
            <span className="count">{c.items.length}</span>
          </header>
          {c.items.length === 0 ? (
            <p className="mut small board-empty">Nada aquí.</p>
          ) : (
            <ul>
              {c.items.map((it) => (
                <li key={it.key}>
                  <BoardCard it={it} hoy={hoy} open={open} />
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  );
}

function BoardCard({ it, hoy, open }: { it: Item; hoy: string; open: (d: Dialog) => void }) {
  const ing = (it.kind === "o" && it.o.tipo === "ingreso") || (it.kind === "p" && it.m.tipo === "ingreso");
  const nombre =
    it.kind === "o"
      ? it.o.total
        ? `${it.o.nombre} ${it.o.numero}/${it.o.total}`
        : it.o.nombre
      : it.kind === "t"
        ? `Pago ${it.x.nombre}`
        : it.m.nota || (ing ? "Ingreso programado" : "Gasto programado");
  const monto =
    it.kind === "o"
      ? it.hecho
        ? toNumber(it.o.monto)
        : toNumber(it.o.falta)
      : it.kind === "t"
        ? it.hecho
          ? toNumber(it.x.pagado)
          : toNumber(it.x.falta)
        : toNumber(it.m.monto);
  const Icon = it.kind === "t" ? IconCard : ing ? IconIncome : IconRepeat;
  // Solo lo urgente (vencido o de aquí a 2 días) lleva el botón en ámbar; lo demás, discreto.
  const btn = it.fecha <= addDays(hoy, 2) ? "pri sm" : "sm";

  return (
    <article className={`bcard ${it.hecho ? "done" : ""}`}>
      <span className="chip" aria-hidden="true">
        <Icon />
      </span>
      <div className="bcard-body">
        <p className="nm">{nombre}</p>
        <p className="small mut">
          {shortDate(it.fecha)}
          {!it.hecho && ` · ${relativo(it.fecha, hoy)}`}
          {it.kind === "p" && " · programado"}
        </p>
        <p className={`num bcard-amt ${ing ? "ok" : ""}`}>
          {ing ? "+" : "−"}
          {money(monto)}
          {it.kind === "o" && it.o.parcial && !it.hecho && <span className="small mut"> falta</span>}
        </p>
      </div>
      {!it.hecho && it.kind === "o" && (
        <button type="button" className={btn} onClick={() => open({ kind: "pay", occ: it.o })}>
          {ing ? "Ya llegó" : it.o.parcial ? "Abonar" : "Ya pagué"}
        </button>
      )}
      {!it.hecho && it.kind === "t" && (
        <button type="button" className={btn} onClick={() => open({ kind: "card-pay", item: it.x })}>
          Pagar
        </button>
      )}
    </article>
  );
}
